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


# ============================================================
# SHIPMENT TRACKING
# ============================================================

def get_shipment_status(tracking_number: Optional[str] = None) -> str:
    """Active shipments with tracking details, carrier, and ETA."""
    where = "WHERE st.tracking_number ILIKE :search" if tracking_number else "WHERE st.status NOT IN ('delivered', 'cancelled')"
    params = {"search": f"%{tracking_number}%"} if tracking_number else {}
    sql = f"""
        SELECT
            st.tracking_number, st.carrier,
            st.origin_location,
            w.name AS destination_warehouse,
            st.shipment_date, st.estimated_arrival, st.actual_arrival,
            st.status,
            (st.estimated_arrival - CURRENT_DATE) AS days_until_arrival,
            po.order_number,
            s.name AS supplier_name,
            st.notes
        FROM shipment_tracking st
        JOIN warehouses w ON w.id = st.destination_warehouse_id
        LEFT JOIN procurement_orders po ON po.id = st.procurement_order_id
        LEFT JOIN suppliers s ON s.id = po.supplier_id
        {where}
        ORDER BY st.estimated_arrival ASC
        LIMIT 20
    """
    rows = _execute(sql, params)
    if not rows:
        return "No active shipments found." if not tracking_number else f"No shipments found matching '{tracking_number}'."
    lines = ["Shipment Tracking:"]
    for r in rows:
        days = f" | ETA: {r['days_until_arrival']} days" if r['days_until_arrival'] is not None else ""
        supplier = f" | Supplier: {r['supplier_name']}" if r['supplier_name'] else ""
        po = f" | PO: {r['order_number']}" if r['order_number'] else ""
        lines.append(
            f"  [{r['status'].upper()}] {r['tracking_number']} | "
            f"Carrier: {r['carrier'] or 'N/A'} | "
            f"From: {r['origin_location'] or 'N/A'} → To: {r['destination_warehouse']} | "
            f"Shipped: {r['shipment_date']}{days}{supplier}{po}"
        )
    return "\n".join(lines)


# ============================================================
# WASTE & SPOILAGE REPORT
# ============================================================

def get_waste_report(days_back: int = 90) -> str:
    """Report on disposed/expired stock and spoilage movements."""
    # 1. Expired or disposed batches from expiry_records
    sql_expired = """
        SELECT
            p.name, p.sku, p.unit_cost,
            w.name AS warehouse_name,
            er.lot_number, er.quantity, er.expiry_date, er.status
        FROM expiry_records er
        JOIN products p ON p.id = er.product_id
        JOIN warehouses w ON w.id = er.warehouse_id
        WHERE (er.status = 'disposed' OR (er.status = 'active' AND er.expiry_date < CURRENT_DATE))
          AND er.expiry_date >= CURRENT_DATE - INTERVAL ':days days'
        ORDER BY er.expiry_date DESC
        LIMIT 30
    """
    # 2. Spoilage movements from stock_movements
    sql_spoilage = """
        SELECT
            p.name, p.sku, p.unit_cost,
            w.name AS warehouse_name,
            sm.quantity, sm.lot_number, sm.created_at, sm.notes
        FROM stock_movements sm
        JOIN products p ON p.id = sm.product_id
        JOIN warehouses w ON w.id = sm.warehouse_id
        WHERE sm.movement_type = 'spoilage'
          AND sm.created_at >= CURRENT_DATE - INTERVAL ':days days'
        ORDER BY sm.created_at DESC
        LIMIT 20
    """
    expired_rows = _execute(sql_expired, {"days": days_back})
    spoilage_rows = _execute(sql_spoilage, {"days": days_back})

    if not expired_rows and not spoilage_rows:
        return f"No waste or spoilage records found in the last {days_back} days."

    lines = [f"Waste & Spoilage Report (Last {days_back} Days):"]

    if expired_rows:
        total_expired_units = sum(r['quantity'] for r in expired_rows)
        total_expired_value = sum(r['quantity'] * float(r['unit_cost']) for r in expired_rows if r['unit_cost'])
        lines.append(f"\n  Expired/Disposed Batches: {len(expired_rows)} records | Total Units: {total_expired_units} | Estimated Loss: LKR {total_expired_value:,.2f}")
        for r in expired_rows:
            loss = f" | Loss: LKR {r['quantity'] * float(r['unit_cost']):,.2f}" if r['unit_cost'] else ""
            lines.append(
                f"    {r['name']} ({r['sku']}) | Lot: {r['lot_number']} | "
                f"Qty: {r['quantity']} | Expired: {r['expiry_date']} | "
                f"Status: {r['status']} | Warehouse: {r['warehouse_name']}{loss}"
            )

    if spoilage_rows:
        total_spoiled_units = sum(r['quantity'] for r in spoilage_rows)
        total_spoiled_value = sum(r['quantity'] * float(r['unit_cost']) for r in spoilage_rows if r['unit_cost'])
        lines.append(f"\n  Spoilage Movements: {len(spoilage_rows)} records | Total Units: {total_spoiled_units} | Estimated Loss: LKR {total_spoiled_value:,.2f}")
        for r in spoilage_rows:
            notes = f" | Notes: {r['notes']}" if r['notes'] else ""
            lines.append(
                f"    {r['name']} ({r['sku']}) | Qty: {r['quantity']} | "
                f"Date: {r['created_at'].strftime('%Y-%m-%d') if hasattr(r['created_at'], 'strftime') else r['created_at']} | "
                f"Warehouse: {r['warehouse_name']}{notes}"
            )

    return "\n".join(lines)


# ============================================================
# STOCK TRANSFER SIMULATION (Read-Only)
# ============================================================

def simulate_stock_transfer(
    product_name: str,
    source_warehouse: str,
    dest_warehouse: str,
    quantity: int,
) -> str:
    """Simulate a stock transfer between warehouses without modifying data.
    Validates availability and shows before/after projections."""
    # Find product
    sql_product = """
        SELECT p.id, p.name, p.sku, p.unit_of_measure, p.reorder_point
        FROM products p WHERE p.name ILIKE :name OR p.sku ILIKE :name LIMIT 1
    """
    products = _execute(sql_product, {"name": f"%{product_name}%"})
    if not products:
        return f"Product '{product_name}' not found in the system."
    product = products[0]

    # Get source warehouse stock
    sql_stock = """
        SELECT w.name AS warehouse_name, w.id AS warehouse_id,
               COALESCE(SUM(i.quantity_available), 0) AS available
        FROM warehouses w
        LEFT JOIN inventory i ON i.warehouse_id = w.id AND i.product_id = :pid
        WHERE w.name ILIKE :wh_name
        GROUP BY w.id, w.name
        LIMIT 1
    """
    source = _execute(sql_stock, {"pid": product["id"], "wh_name": f"%{source_warehouse}%"})
    dest = _execute(sql_stock, {"pid": product["id"], "wh_name": f"%{dest_warehouse}%"})

    if not source:
        return f"Source warehouse '{source_warehouse}' not found."
    if not dest:
        return f"Destination warehouse '{dest_warehouse}' not found."

    src = source[0]
    dst = dest[0]
    src_available = int(src['available'])
    dst_available = int(dst['available'])

    lines = [f"Stock Transfer Simulation — {product['name']} ({product['sku']}):"]
    lines.append(f"  Transfer: {quantity} {product['unit_of_measure']} from {src['warehouse_name']} → {dst['warehouse_name']}")
    lines.append("")

    if quantity > src_available:
        lines.append(f"  TRANSFER BLOCKED: Insufficient stock at {src['warehouse_name']}.")
        lines.append(f"  Available: {src_available} {product['unit_of_measure']} | Requested: {quantity}")
        lines.append(f"  Maximum transferable: {src_available} {product['unit_of_measure']}")
        return "\n".join(lines)

    src_after = src_available - quantity
    dst_after = dst_available + quantity

    lines.append(f"  TRANSFER FEASIBLE")
    lines.append(f"  {src['warehouse_name']}: {src_available} → {src_after} {product['unit_of_measure']}")
    lines.append(f"  {dst['warehouse_name']}: {dst_available} → {dst_after} {product['unit_of_measure']}")

    if src_after < product['reorder_point']:
        lines.append(f"  WARNING: Source warehouse would drop below reorder point ({product['reorder_point']})")

    return "\n".join(lines)


# ============================================================
# DEMAND FORECASTING / REORDER PREDICTION
# ============================================================

def get_reorder_forecast(warehouse_id: Optional[str] = None) -> str:
    """Estimate days until stockout based on recent consumption patterns.
    Uses stock movement history (issues, spoilage) over last 30 days."""
    where = "AND sm.warehouse_id = :wh_id" if warehouse_id else ""
    params = {"wh_id": warehouse_id} if warehouse_id else {}
    sql = """
        SELECT
            p.name, p.sku, p.unit_of_measure, p.reorder_point, p.reorder_quantity,
            w.name AS warehouse_name,
            i.quantity_available AS current_stock,
            s.name AS supplier_name,
            s.payment_terms AS lead_time_days,
            COALESCE(consumption.daily_usage, 0) AS avg_daily_usage
        FROM inventory i
        JOIN products p ON p.id = i.product_id
        JOIN warehouses w ON w.id = i.warehouse_id
        LEFT JOIN suppliers s ON s.id = p.supplier_id
        LEFT JOIN LATERAL (
            SELECT
                COALESCE(SUM(sm.quantity)::FLOAT / NULLIF(GREATEST(
                    (CURRENT_DATE - MIN(sm.created_at::date)), 1
                ), 0), 0) AS daily_usage
            FROM stock_movements sm
            WHERE sm.product_id = i.product_id
              AND sm.warehouse_id = i.warehouse_id
              AND sm.movement_type IN ('issue', 'spoilage', 'transfer_out')
              AND sm.created_at >= CURRENT_DATE - INTERVAL '30 days'
        ) consumption ON true
        WHERE i.quantity_available < p.reorder_point * 2
        """ + where + """
        ORDER BY
            CASE WHEN consumption.daily_usage > 0
                 THEN i.quantity_available / consumption.daily_usage
                 ELSE 9999 END ASC
        LIMIT 20
    """
    rows = _execute(sql, params)
    if not rows:
        return "All products are well-stocked. No reorder predictions needed at this time."
    lines = ["Reorder Forecast — Products Approaching Stockout:"]
    for r in rows:
        daily = float(r['avg_daily_usage'])
        stock = int(r['current_stock'])
        lead = int(r['lead_time_days']) if r['lead_time_days'] else 14

        if daily > 0:
            days_until_out = int(stock / daily)
            urgency = "CRITICAL" if days_until_out <= lead else "WARNING" if days_until_out <= lead * 2 else "MONITOR"
        else:
            days_until_out = -1  # no consumption data
            urgency = "LOW USAGE"

        supplier = r['supplier_name'] or 'Unassigned'
        days_str = f"{days_until_out} days to stockout" if days_until_out >= 0 else "No recent consumption data"

        lines.append(
            f"  [{urgency}] {r['name']} ({r['sku']}) @ {r['warehouse_name']}: "
            f"Stock={stock} | Daily Usage={daily:.1f}/day | {days_str} | "
            f"Reorder Qty: {r['reorder_quantity']} | Supplier: {supplier} (Lead: {lead}d)"
        )
    return "\n".join(lines)
