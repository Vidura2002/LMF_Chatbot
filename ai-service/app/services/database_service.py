"""
Database Retrieval Service
--------------------------
Executes SAFE, PARAMETERIZED SQL queries against PostgreSQL.
The LLM never sees or calls this directly — only the LangGraph workflow does.
All query methods return formatted context strings ready for prompt injection.
"""
from __future__ import annotations
import logging
from typing import Optional
from sqlalchemy import create_engine, text
from sqlalchemy.pool import QueuePool
from app.config import settings

logger = logging.getLogger(__name__)

# Connection pool — shared across requests
_engine = None


def get_engine():
    global _engine
    if _engine is None:
        _engine = create_engine(
            settings.DATABASE_URL,
            poolclass=QueuePool,
            pool_size=5,
            max_overflow=10,
            pool_pre_ping=True,    # reconnect on stale connections
        )
    return _engine


def _execute(sql: str, params: dict) -> list[dict]:
    """Execute parameterized query and return list of row dicts."""
    with get_engine().connect() as conn:
        result = conn.execute(text(sql), params)
        rows = result.mappings().all()
        return [dict(r) for r in rows]


# ============================================================
# STOCK QUERIES
# ============================================================

def get_inventory_summary(warehouse_id: Optional[str] = None) -> str:
    """Total inventory value and unit count across all products."""
    where = "WHERE i.warehouse_id = :wh_id" if warehouse_id else ""
    params = {"wh_id": warehouse_id} if warehouse_id else {}
    sql = f"""
        SELECT
            p.sku, p.name, p.unit_of_measure,
            w.name AS warehouse_name,
            SUM(i.quantity_on_hand) AS total_units,
            SUM(i.quantity_available) AS available_units,
            SUM(i.quantity_reserved) AS reserved_units,
            p.reorder_point,
            CASE WHEN SUM(i.quantity_available) < p.reorder_point THEN 'LOW STOCK' ELSE 'OK' END AS status
        FROM inventory i
        JOIN products p ON p.id = i.product_id
        JOIN warehouses w ON w.id = i.warehouse_id
        {where}
        GROUP BY p.id, p.sku, p.name, p.unit_of_measure, w.name, p.reorder_point
        ORDER BY status DESC, p.name
        LIMIT 50
    """
    rows = _execute(sql, params)
    if not rows:
        return "No inventory records found."
    lines = ["Current Inventory Status:"]
    for r in rows:
        lines.append(
            f"  [{r['status']}] {r['name']} ({r['sku']}) | "
            f"Warehouse: {r['warehouse_name']} | "
            f"On Hand: {r['total_units']} | Available: {r['available_units']} | "
            f"Reserved: {r['reserved_units']} | Reorder Point: {r['reorder_point']} {r['unit_of_measure']}"
        )
    return "\n".join(lines)


def get_stock_for_product(product_name_or_sku: str) -> str:
    """Get stock levels and pricing for a specific product by name (fuzzy) or SKU."""
    sql = """
        SELECT
            p.sku, p.name, p.unit_of_measure, p.reorder_point,
            p.unit_cost, p.selling_price,
            w.name AS warehouse_name, w.city,
            i.quantity_on_hand, i.quantity_available, i.quantity_reserved,
            i.lot_number, i.expiry_date,
            CASE WHEN i.quantity_available < p.reorder_point THEN TRUE ELSE FALSE END AS is_low_stock
        FROM inventory i
        JOIN products p ON p.id = i.product_id
        JOIN warehouses w ON w.id = i.warehouse_id
        WHERE p.name ILIKE :search OR p.sku ILIKE :search
        ORDER BY w.name
        LIMIT 20
    """
    rows = _execute(sql, {"search": f"%{product_name_or_sku}%"})
    if not rows:
        # Also try products table directly (for price queries even if no inventory row)
        sql_product = """
            SELECT p.sku, p.name, p.unit_of_measure, p.unit_cost, p.selling_price,
                   p.shelf_life_days, p.reorder_point
            FROM products p
            WHERE p.name ILIKE :search OR p.sku ILIKE :search
            LIMIT 5
        """
        prod_rows = _execute(sql_product, {"search": f"%{product_name_or_sku}%"})
        if not prod_rows:
            return f"No product found matching '{product_name_or_sku}'."
        lines = [f"Product details for '{product_name_or_sku}':"]
        for r in prod_rows:
            price = f"LKR {r['selling_price']:,.2f}" if r['selling_price'] else "N/A"
            cost = f"LKR {r['unit_cost']:,.2f}" if r['unit_cost'] else "N/A"
            lines.append(
                f"  {r['name']} ({r['sku']}) | Unit: {r['unit_of_measure']} | "
                f"Unit Cost: {cost} | Selling Price: {price}"
            )
        return "\n".join(lines)
    lines = [f"Stock levels for '{product_name_or_sku}':"]
    for r in rows:
        low = " ⚠️ LOW STOCK" if r['is_low_stock'] else ""
        expiry = f" | Expires: {r['expiry_date']}" if r['expiry_date'] else ""
        price = f" | Selling Price: LKR {r['selling_price']:,.2f}" if r['selling_price'] else ""
        cost = f" | Unit Cost: LKR {r['unit_cost']:,.2f}" if r['unit_cost'] else ""
        lines.append(
            f"  {r['warehouse_name']} ({r['city']}): "
            f"Available={r['quantity_available']} {r['unit_of_measure']}"
            f"{cost}{price}{expiry}{low}"
        )
    return "\n".join(lines)


def get_low_stock_products(warehouse_id: Optional[str] = None) -> str:
    """Products currently below their reorder point."""
    where = "AND i.warehouse_id = :wh_id" if warehouse_id else ""
    params = {"wh_id": warehouse_id} if warehouse_id else {}
    sql = f"""
        SELECT
            p.sku, p.name, p.unit_of_measure,
            w.name AS warehouse_name,
            i.quantity_available,
            p.reorder_point,
            p.reorder_quantity,
            (p.reorder_point - i.quantity_available) AS units_short,
            s.name AS preferred_supplier
        FROM inventory i
        JOIN products p ON p.id = i.product_id
        JOIN warehouses w ON w.id = i.warehouse_id
        LEFT JOIN suppliers s ON s.id = p.supplier_id
        WHERE i.quantity_available < p.reorder_point
        {where}
        ORDER BY (i.quantity_available::float / NULLIF(p.reorder_point, 0)) ASC
        LIMIT 20
    """
    rows = _execute(sql, params)
    if not rows:
        return "No products are currently below reorder point. Stock levels are healthy."
    lines = [f"Low Stock Alert — {len(rows)} product(s) below reorder point:"]
    for r in rows:
        lines.append(
            f"  ⚠️  {r['name']} ({r['sku']}) @ {r['warehouse_name']}: "
            f"Available={r['quantity_available']} | Reorder Point={r['reorder_point']} | "
            f"Short by {r['units_short']} units | Suggest ordering {r['reorder_quantity']} | "
            f"Supplier: {r['preferred_supplier'] or 'Not assigned'}"
        )
    return "\n".join(lines)


def get_expiry_alerts(days_ahead: int = 30, warehouse_id: Optional[str] = None) -> str:
    """Products expiring within N days."""
    where = "AND er.warehouse_id = :wh_id" if warehouse_id else ""
    params = {"days": days_ahead, "wh_id": warehouse_id} if warehouse_id else {"days": days_ahead}
    sql = f"""
        SELECT
            p.name, p.sku,
            w.name AS warehouse_name,
            er.lot_number,
            er.quantity,
            er.expiry_date,
            (er.expiry_date - CURRENT_DATE) AS days_to_expiry,
            CASE
                WHEN er.expiry_date < CURRENT_DATE THEN 'expired'
                WHEN er.expiry_date - CURRENT_DATE <= 7 THEN 'critical'
                WHEN er.expiry_date - CURRENT_DATE <= 30 THEN 'warning'
                WHEN er.expiry_date - CURRENT_DATE <= 90 THEN 'monitor'
                ELSE 'safe'
            END AS risk_level
        FROM expiry_records er
        JOIN products p ON p.id = er.product_id
        JOIN warehouses w ON w.id = er.warehouse_id
        WHERE er.status = 'active'
          AND (er.expiry_date - CURRENT_DATE) <= :days
          AND er.expiry_date >= CURRENT_DATE
        {where}
        ORDER BY er.expiry_date ASC
        LIMIT 30
    """
    rows = _execute(sql, params)
    if not rows:
        return f"No products expiring within the next {days_ahead} days."
    lines = [f"Expiry Alert — Products expiring within {days_ahead} days:"]
    for r in rows:
        icon = "🔴" if r['risk_level'] == 'critical' else "🟡" if r['risk_level'] == 'warning' else "🟠"
        lines.append(
            f"  {icon} [{r['risk_level'].upper()}] {r['name']} ({r['sku']}) | "
            f"Lot: {r['lot_number']} | Qty: {r['quantity']} units | "
            f"Expires: {r['expiry_date']} ({r['days_to_expiry']} days) | "
            f"Warehouse: {r['warehouse_name']}"
        )
    return "\n".join(lines)


def get_warehouse_summary() -> str:
    """Overview of all warehouses with stock totals, manager, and temperature details."""
    sql = """
        SELECT
            w.code, w.name, w.city, w.location,
            w.is_cold_storage,
            w.temperature_min, w.temperature_max,
            w.manager_name, w.contact_phone,
            w.capacity_sqm,
            w.status AS warehouse_status,
            COUNT(DISTINCT i.product_id) AS product_count,
            SUM(i.quantity_on_hand) AS total_units,
            SUM(i.quantity_available) AS available_units
        FROM warehouses w
        LEFT JOIN inventory i ON i.warehouse_id = w.id
        GROUP BY w.id, w.code, w.name, w.city, w.location, w.is_cold_storage,
                 w.temperature_min, w.temperature_max, w.manager_name,
                 w.contact_phone, w.capacity_sqm, w.status
        ORDER BY w.name
    """
    rows = _execute(sql, {})
    if not rows:
        return "No warehouse data available."
    lines = ["Warehouse Summary:"]
    for r in rows:
        cold = " [COLD STORAGE]" if r['is_cold_storage'] else ""
        temp = ""
        if r['temperature_min'] is not None and r['temperature_max'] is not None:
            temp = f" | Temp Range: {r['temperature_min']}°C to {r['temperature_max']}°C"
        elif r['temperature_max'] is not None:
            temp = f" | Max Temp: {r['temperature_max']}°C"
        manager = f" | Manager: {r['manager_name']}" if r['manager_name'] else ""
        phone = f" | Phone: {r['contact_phone']}" if r['contact_phone'] else ""
        lines.append(
            f"  {r['name']} ({r['code']}) — {r['city']}, {r['location']}{cold} | "
            f"Status: {r['warehouse_status']} | Capacity: {r['capacity_sqm']} sqm"
            f"{temp}{manager}{phone} | "
            f"Products: {r['product_count']} | "
            f"Total Units: {r['total_units'] or 0} | Available: {r['available_units'] or 0}"
        )
    return "\n".join(lines)


def get_supplier_info(supplier_name: Optional[str] = None) -> str:
    """Retrieve supplier records, optionally filtered by name."""
    where = "WHERE s.name ILIKE :name" if supplier_name else "WHERE 1=1"
    params = {"name": f"%{supplier_name}%"} if supplier_name else {}
    sql = f"""
        SELECT
            s.code, s.name, s.contact_person, s.email, s.phone,
            s.supplier_type, s.payment_terms, s.reliability_score, s.status,
            COUNT(p.id) AS product_count
        FROM suppliers s
        LEFT JOIN products p ON p.supplier_id = s.id AND p.is_active = TRUE
        {where}
        GROUP BY s.id, s.code, s.name, s.contact_person, s.email, s.phone,
                 s.supplier_type, s.payment_terms, s.reliability_score, s.status
        ORDER BY s.name
        LIMIT 20
    """
    rows = _execute(sql, params)
    if not rows:
        return "No supplier records found."
    lines = ["Supplier Information:"]
    for r in rows:
        lines.append(
            f"  {r['name']} ({r['code']}) | Type: {r['supplier_type']} | "
            f"Contact: {r['contact_person']} ({r['email']}) | "
            f"Payment Terms: {r['payment_terms']} days | "
            f"Reliability: {r['reliability_score']}/10 | "
            f"Active Products: {r['product_count']} | Status: {r['status']}"
        )
    return "\n".join(lines)


def get_stock_movements(product_name: Optional[str] = None, limit: int = 20) -> str:
    """Recent stock movement history."""
    where = "AND p.name ILIKE :name" if product_name else ""
    params = {"limit": limit}
    if product_name:
        params["name"] = f"%{product_name}%"
    sql = f"""
        SELECT
            sm.created_at, sm.movement_type,
            p.name AS product_name, p.sku,
            w.name AS warehouse_name,
            sm.quantity, sm.quantity_before, sm.quantity_after,
            sm.lot_number, sm.performed_by, sm.notes
        FROM stock_movements sm
        JOIN products p ON p.id = sm.product_id
        JOIN warehouses w ON w.id = sm.warehouse_id
        WHERE 1=1 {where}
        ORDER BY sm.created_at DESC
        LIMIT :limit
    """
    rows = _execute(sql, params)
    if not rows:
        return "No stock movement records found."
    lines = ["Recent Stock Movements:"]
    for r in rows:
        lines.append(
            f"  [{r['created_at'].strftime('%Y-%m-%d %H:%M') if hasattr(r['created_at'], 'strftime') else r['created_at']}] "
            f"{r['movement_type'].upper()} | {r['product_name']} ({r['sku']}) | "
            f"Qty: {r['quantity']} | Before: {r['quantity_before']} → After: {r['quantity_after']} | "
            f"Warehouse: {r['warehouse_name']} | By: {r['performed_by'] or 'System'}"
        )
    return "\n".join(lines)


def get_procurement_status() -> str:
    """Open and recent procurement orders."""
    sql = """
        SELECT
            po.order_number, po.status, po.order_date,
            po.expected_delivery, po.total_value,
            s.name AS supplier_name,
            w.name AS destination_warehouse,
            COUNT(poi.id) AS line_items
        FROM procurement_orders po
        JOIN suppliers s ON s.id = po.supplier_id
        JOIN warehouses w ON w.id = po.warehouse_id
        JOIN procurement_order_items poi ON poi.order_id = po.id
        WHERE po.status NOT IN ('received', 'cancelled')
        GROUP BY po.id, po.order_number, po.status, po.order_date,
                 po.expected_delivery, po.total_value, s.name, w.name
        ORDER BY po.order_date DESC
        LIMIT 15
    """
    rows = _execute(sql, {})
    if not rows:
        return "No active procurement orders found."
    lines = ["Active Procurement Orders:"]
    for r in rows:
        lines.append(
            f"  {r['order_number']} | Status: {r['status'].upper()} | "
            f"Supplier: {r['supplier_name']} | To: {r['destination_warehouse']} | "
            f"Expected: {r['expected_delivery']} | Value: LKR {r['total_value']:,.2f} | "
            f"Line Items: {r['line_items']}"
        )
    return "\n".join(lines)


def get_analytics_dashboard() -> str:
    """High-level analytics snapshot for executive summary."""
    sql_totals = """
        SELECT
            COUNT(DISTINCT i.product_id) AS total_products,
            SUM(i.quantity_on_hand) AS total_units,
            SUM(i.quantity_available) AS total_available,
            COUNT(DISTINCT i.warehouse_id) AS active_warehouses
        FROM inventory i
    """
    sql_low = "SELECT COUNT(*) AS low_stock_count FROM inventory i JOIN products p ON p.id = i.product_id WHERE i.quantity_available < p.reorder_point"
    sql_expiry = "SELECT COUNT(*) AS expiry_count FROM expiry_records WHERE status='active' AND (expiry_date - CURRENT_DATE) <= 30"
    sql_pending = "SELECT COUNT(*) AS pending_orders FROM procurement_orders WHERE status NOT IN ('received','cancelled')"

    totals = _execute(sql_totals, {})[0]
    low = _execute(sql_low, {})[0]
    expiry = _execute(sql_expiry, {})[0]
    pending = _execute(sql_pending, {})[0]

    return (
        f"Lanka Milk Foods — Inventory Analytics Snapshot:\n"
        f"  Total Products Tracked: {totals['total_products']}\n"
        f"  Total Units in Stock: {totals['total_units']:,}\n"
        f"  Available Units: {totals['total_available']:,}\n"
        f"  Active Warehouses: {totals['active_warehouses']}\n"
        f"  Products Below Reorder Point: {low['low_stock_count']}\n"
        f"  Items Expiring Within 30 Days: {expiry['expiry_count']}\n"
        f"  Open Procurement Orders: {pending['pending_orders']}"
    )
