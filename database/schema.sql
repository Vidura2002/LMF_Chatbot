-- ============================================================
-- Lanka Milk Foods — Enterprise Inventory Database Schema
-- PostgreSQL 15+
-- ============================================================

-- Extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm"; -- for text search

-- ============================================================
-- WAREHOUSES
-- ============================================================
CREATE TABLE warehouses (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    code            VARCHAR(20) UNIQUE NOT NULL,
    name            VARCHAR(100) NOT NULL,
    location        VARCHAR(200) NOT NULL,
    city            VARCHAR(100) NOT NULL,
    capacity_sqm    DECIMAL(10,2) NOT NULL,
    temperature_min DECIMAL(5,2),                 -- cold chain warehouses
    temperature_max DECIMAL(5,2),
    is_cold_storage BOOLEAN DEFAULT FALSE,
    manager_name    VARCHAR(100),
    contact_phone   VARCHAR(20),
    status          VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active','maintenance','inactive')),
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- SUPPLIERS
-- ============================================================
CREATE TABLE suppliers (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    code            VARCHAR(20) UNIQUE NOT NULL,
    name            VARCHAR(150) NOT NULL,
    contact_person  VARCHAR(100),
    email           VARCHAR(150),
    phone           VARCHAR(20),
    address         TEXT,
    city            VARCHAR(100),
    country         VARCHAR(100) DEFAULT 'Sri Lanka',
    supplier_type   VARCHAR(50) CHECK (supplier_type IN ('raw_material','packaging','equipment','logistics')),
    payment_terms   INTEGER DEFAULT 30,           -- days
    reliability_score DECIMAL(3,1) DEFAULT 8.0 CHECK (reliability_score BETWEEN 0 AND 10),
    status          VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active','inactive','suspended')),
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- PRODUCT CATEGORIES
-- ============================================================
CREATE TABLE product_categories (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    code            VARCHAR(20) UNIQUE NOT NULL,
    name            VARCHAR(100) NOT NULL,
    description     TEXT,
    requires_cold_chain BOOLEAN DEFAULT FALSE,
    parent_id       UUID REFERENCES product_categories(id)
);

-- ============================================================
-- PRODUCTS
-- ============================================================
CREATE TABLE products (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    sku                 VARCHAR(50) UNIQUE NOT NULL,
    name                VARCHAR(200) NOT NULL,
    description         TEXT,
    category_id         UUID NOT NULL REFERENCES product_categories(id),
    unit_of_measure     VARCHAR(20) NOT NULL,          -- litres, kg, units, packs
    pack_size           DECIMAL(10,3),                  -- e.g. 1.0 for 1L pack
    unit_cost           DECIMAL(12,2) NOT NULL,
    selling_price       DECIMAL(12,2),
    reorder_point       INTEGER NOT NULL DEFAULT 100,   -- trigger restock below this
    reorder_quantity    INTEGER NOT NULL DEFAULT 500,   -- how much to reorder
    shelf_life_days     INTEGER,                        -- null = non-perishable
    requires_cold_chain BOOLEAN DEFAULT FALSE,
    storage_temp_min    DECIMAL(5,2),
    storage_temp_max    DECIMAL(5,2),
    supplier_id         UUID REFERENCES suppliers(id),
    is_active           BOOLEAN DEFAULT TRUE,
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- INVENTORY (Current stock per warehouse per product)
-- ============================================================
CREATE TABLE inventory (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    product_id          UUID NOT NULL REFERENCES products(id),
    warehouse_id        UUID NOT NULL REFERENCES warehouses(id),
    quantity_on_hand    INTEGER NOT NULL DEFAULT 0 CHECK (quantity_on_hand >= 0),
    quantity_reserved   INTEGER NOT NULL DEFAULT 0 CHECK (quantity_reserved >= 0),
    quantity_available  INTEGER GENERATED ALWAYS AS (quantity_on_hand - quantity_reserved) STORED,
    lot_number          VARCHAR(50),
    manufacture_date    DATE,
    expiry_date         DATE,
    last_counted_at     TIMESTAMPTZ,
    last_movement_at    TIMESTAMPTZ DEFAULT NOW(),
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (product_id, warehouse_id, lot_number)
);

-- ============================================================
-- STOCK MOVEMENTS (Full audit trail)
-- ============================================================
CREATE TABLE stock_movements (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    product_id          UUID NOT NULL REFERENCES products(id),
    warehouse_id        UUID NOT NULL REFERENCES warehouses(id),
    movement_type       VARCHAR(30) NOT NULL CHECK (movement_type IN (
                            'receipt','issue','transfer_in','transfer_out',
                            'adjustment_positive','adjustment_negative',
                            'production_output','spoilage','return'
                        )),
    quantity            INTEGER NOT NULL,
    quantity_before     INTEGER NOT NULL,
    quantity_after      INTEGER NOT NULL,
    lot_number          VARCHAR(50),
    reference_type      VARCHAR(50),               -- 'purchase_order','sales_order','transfer'
    reference_id        UUID,
    unit_cost           DECIMAL(12,2),
    notes               TEXT,
    performed_by        VARCHAR(100),
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- EXPIRY TRACKING
-- ============================================================
CREATE TABLE expiry_records (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    product_id          UUID NOT NULL REFERENCES products(id),
    warehouse_id        UUID NOT NULL REFERENCES warehouses(id),
    lot_number          VARCHAR(50) NOT NULL,
    quantity            INTEGER NOT NULL,
    manufacture_date    DATE NOT NULL,
    expiry_date         DATE NOT NULL,
    status              VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active','disposed','sold','transferred')),
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- PROCUREMENT ORDERS
-- ============================================================
CREATE TABLE procurement_orders (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    order_number        VARCHAR(50) UNIQUE NOT NULL,
    supplier_id         UUID NOT NULL REFERENCES suppliers(id),
    warehouse_id        UUID NOT NULL REFERENCES warehouses(id),
    status              VARCHAR(30) DEFAULT 'draft' CHECK (status IN (
                            'draft','submitted','approved','dispatched',
                            'partially_received','received','cancelled'
                        )),
    order_date          DATE NOT NULL DEFAULT CURRENT_DATE,
    expected_delivery   DATE,
    actual_delivery     DATE,
    total_value         DECIMAL(14,2),
    notes               TEXT,
    approved_by         VARCHAR(100),
    created_by          VARCHAR(100),
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE procurement_order_items (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    order_id            UUID NOT NULL REFERENCES procurement_orders(id) ON DELETE CASCADE,
    product_id          UUID NOT NULL REFERENCES products(id),
    quantity_ordered    INTEGER NOT NULL CHECK (quantity_ordered > 0),
    quantity_received   INTEGER DEFAULT 0,
    unit_cost           DECIMAL(12,2) NOT NULL,
    line_total          DECIMAL(14,2) GENERATED ALWAYS AS (quantity_ordered * unit_cost) STORED,
    notes               TEXT
);

-- ============================================================
-- SHIPMENT TRACKING
-- ============================================================
CREATE TABLE shipment_tracking (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tracking_number     VARCHAR(100) UNIQUE NOT NULL,
    procurement_order_id UUID REFERENCES procurement_orders(id),
    carrier             VARCHAR(100),
    origin_location     VARCHAR(200),
    destination_warehouse_id UUID NOT NULL REFERENCES warehouses(id),
    shipment_date       DATE,
    estimated_arrival   DATE,
    actual_arrival      DATE,
    status              VARCHAR(30) DEFAULT 'pending' CHECK (status IN (
                            'pending','in_transit','out_for_delivery',
                            'delivered','delayed','cancelled'
                        )),
    temperature_log     JSONB,                     -- cold chain temperature readings
    notes               TEXT,
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- WAREHOUSE LOGS (Operations audit)
-- ============================================================
CREATE TABLE warehouse_logs (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    warehouse_id        UUID NOT NULL REFERENCES warehouses(id),
    log_type            VARCHAR(50) NOT NULL,      -- 'temperature_alert','access','inspection'
    severity            VARCHAR(20) DEFAULT 'info' CHECK (severity IN ('info','warning','critical')),
    message             TEXT NOT NULL,
    details             JSONB,
    logged_by           VARCHAR(100),
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- USERS (for auth — basic table, JWT handles sessions)
-- ============================================================
CREATE TABLE users (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email               VARCHAR(150) UNIQUE NOT NULL,
    password_hash       VARCHAR(255) NOT NULL,
    full_name           VARCHAR(100) NOT NULL,
    role                VARCHAR(30) DEFAULT 'viewer' CHECK (role IN ('admin','manager','analyst','viewer')),
    warehouse_id        UUID REFERENCES warehouses(id), -- restrict to specific warehouse (optional)
    is_active           BOOLEAN DEFAULT TRUE,
    last_login_at       TIMESTAMPTZ,
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- INDEXES — Optimized for common query patterns
-- ============================================================

-- Inventory lookups
CREATE INDEX idx_inventory_product_warehouse ON inventory(product_id, warehouse_id);
CREATE INDEX idx_inventory_warehouse ON inventory(warehouse_id);
CREATE INDEX idx_inventory_low_stock ON inventory(product_id, quantity_available)
    WHERE quantity_available < 100;

-- Expiry monitoring
CREATE INDEX idx_expiry_date ON expiry_records(expiry_date) WHERE status = 'active';
CREATE INDEX idx_expiry_risk ON expiry_records(expiry_date) WHERE status = 'active';
CREATE INDEX idx_expiry_warehouse ON expiry_records(warehouse_id, expiry_date);

-- Stock movements audit
CREATE INDEX idx_movements_product ON stock_movements(product_id, created_at DESC);
CREATE INDEX idx_movements_warehouse ON stock_movements(warehouse_id, created_at DESC);
CREATE INDEX idx_movements_type ON stock_movements(movement_type, created_at DESC);

-- Procurement
CREATE INDEX idx_procurement_status ON procurement_orders(status, order_date DESC);
CREATE INDEX idx_procurement_supplier ON procurement_orders(supplier_id, order_date DESC);

-- Product search
CREATE INDEX idx_products_sku ON products(sku);
CREATE INDEX idx_products_name_trgm ON products USING gin(name gin_trgm_ops);

-- Shipment tracking
CREATE INDEX idx_shipments_status ON shipment_tracking(status, estimated_arrival);

-- ============================================================
-- TRIGGERS — auto-update updated_at
-- ============================================================
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_warehouses_updated BEFORE UPDATE ON warehouses
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();
CREATE TRIGGER trg_suppliers_updated BEFORE UPDATE ON suppliers
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();
CREATE TRIGGER trg_products_updated BEFORE UPDATE ON products
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();
CREATE TRIGGER trg_inventory_updated BEFORE UPDATE ON inventory
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();
CREATE TRIGGER trg_expiry_updated BEFORE UPDATE ON expiry_records
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();
CREATE TRIGGER trg_procurement_updated BEFORE UPDATE ON procurement_orders
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();
CREATE TRIGGER trg_shipment_updated BEFORE UPDATE ON shipment_tracking
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();
