-- ============================================================
-- Lanka Milk Foods — Realistic Seed Data
-- Run AFTER schema.sql
-- ============================================================

-- WAREHOUSES
INSERT INTO warehouses (id, code, name, location, city, capacity_sqm, temperature_min, temperature_max, is_cold_storage, manager_name, contact_phone, status) VALUES
('a1000000-0000-0000-0000-000000000001', 'WH-COL-01', 'Colombo Central Warehouse', 'No. 45, Baseline Road, Dematagoda', 'Colombo', 5000.00, 2.0, 8.0, TRUE, 'Ruwan Perera', '+94711234567', 'active'),
('a1000000-0000-0000-0000-000000000002', 'WH-KAN-01', 'Kandy Regional Warehouse', 'No. 12, Katugastota Road', 'Kandy', 3200.00, 2.0, 8.0, TRUE, 'Thilini Fernando', '+94712345678', 'active'),
('a1000000-0000-0000-0000-000000000003', 'WH-GAL-01', 'Galle Southern Hub', 'No. 78, Wakwella Road', 'Galle', 2800.00, NULL, NULL, FALSE, 'Amal Silva', '+94713456789', 'active'),
('a1000000-0000-0000-0000-000000000004', 'WH-JAF-01', 'Jaffna Northern Depot', 'No. 23, KKS Road', 'Jaffna', 1500.00, NULL, NULL, FALSE, 'Priya Krishnamurthy', '+94714567890', 'active'),
('a1000000-0000-0000-0000-000000000005', 'WH-COL-02', 'Colombo Port Logistics Hub', 'No. 8, Bandar Watta, Peliyagoda', 'Colombo', 8000.00, 4.0, 10.0, TRUE, 'Dinesh Jayawardena', '+94715678901', 'active');

-- SUPPLIERS
INSERT INTO suppliers (id, code, name, contact_person, email, phone, address, city, supplier_type, payment_terms, reliability_score, status) VALUES
('b1000000-0000-0000-0000-000000000001', 'SUP-001', 'Ambewela Farm Products Ltd', 'Nimal Wickramasinghe', 'nimal@ambewela.lk', '+94812234567', 'Ambewela, Nuwara Eliya', 'Nuwara Eliya', 'raw_material', 30, 9.2, 'active'),
('b1000000-0000-0000-0000-000000000002', 'SUP-002', 'Highland Dairy Farms', 'Chandrika Karunaratne', 'chandrika@highland.lk', '+94812345678', 'Welimada, Badulla', 'Badulla', 'raw_material', 45, 8.8, 'active'),
('b1000000-0000-0000-0000-000000000003', 'SUP-003', 'Tetra Pak Lanka (Pvt) Ltd', 'Suresh Mendis', 'suresh@tetrapak.lk', '+94112456789', 'Ekala Industrial Zone', 'Colombo', 'packaging', 60, 9.5, 'active'),
('b1000000-0000-0000-0000-000000000004', 'SUP-004', 'Ceylon Sugar Corporation', 'Lakshmi Balasingham', 'lakshmi@ceylonsugar.lk', '+94112567890', 'Kantale Sugar Complex', 'Trincomalee', 'raw_material', 30, 8.1, 'active'),
('b1000000-0000-0000-0000-000000000005', 'SUP-005', 'Lanka Refrigerated Logistics', 'Harsha Rathnayake', 'harsha@lrl.lk', '+94112678901', 'No. 34, Bloemendhal Road', 'Colombo', 'logistics', 14, 8.5, 'active'),
('b1000000-0000-0000-0000-000000000006', 'SUP-006', 'Kelani Valley Packaging', 'Sanjeewa Dissanayake', 'sanjeewa@kvp.lk', '+94362789012', 'Peliyagoda Industrial Area', 'Colombo', 'packaging', 30, 7.9, 'active');

-- PRODUCT CATEGORIES
INSERT INTO product_categories (id, code, name, description, requires_cold_chain) VALUES
('c1000000-0000-0000-0000-000000000001', 'CAT-FM', 'Fresh Milk', 'Pasteurized and homogenized fresh milk products', TRUE),
('c1000000-0000-0000-0000-000000000002', 'CAT-YOG', 'Yogurt', 'Set and stirred yogurt varieties', TRUE),
('c1000000-0000-0000-0000-000000000003', 'CAT-CHS', 'Cheese', 'Natural and processed cheese products', TRUE),
('c1000000-0000-0000-0000-000000000004', 'CAT-BUT', 'Butter & Cream', 'Dairy butter and cream products', TRUE),
('c1000000-0000-0000-0000-000000000005', 'CAT-UHT', 'UHT Milk', 'Ultra High Temperature treated long-life milk', FALSE),
('c1000000-0000-0000-0000-000000000006', 'CAT-PWD', 'Milk Powder', 'Full cream and skim milk powder', FALSE),
('c1000000-0000-0000-0000-000000000007', 'CAT-ICE', 'Ice Cream', 'Ice cream and frozen dairy desserts', TRUE),
('c1000000-0000-0000-0000-000000000008', 'CAT-PKG', 'Packaging Materials', 'Tetra pak, bottles, lids, labels', FALSE);

-- PRODUCTS
INSERT INTO products (id, sku, name, description, category_id, unit_of_measure, pack_size, unit_cost, selling_price, reorder_point, reorder_quantity, shelf_life_days, requires_cold_chain, storage_temp_min, storage_temp_max, supplier_id) VALUES
-- Fresh Milk
('d1000000-0000-0000-0000-000000000001', 'LMF-FM-001', 'Lanka Fresh Milk 1L', 'Full cream pasteurized milk 1 litre pack', 'c1000000-0000-0000-0000-000000000001', 'units', 1.000, 185.00, 230.00, 500, 2000, 7, TRUE, 2.0, 6.0, 'b1000000-0000-0000-0000-000000000001'),
('d1000000-0000-0000-0000-000000000002', 'LMF-FM-002', 'Lanka Fresh Milk 500ml', 'Full cream pasteurized milk 500ml pack', 'c1000000-0000-0000-0000-000000000001', 'units', 0.500, 95.00, 120.00, 800, 3000, 7, TRUE, 2.0, 6.0, 'b1000000-0000-0000-0000-000000000001'),
('d1000000-0000-0000-0000-000000000003', 'LMF-FM-003', 'Toned Milk 1L', 'Toned milk with reduced fat content', 'c1000000-0000-0000-0000-000000000001', 'units', 1.000, 160.00, 200.00, 300, 1500, 7, TRUE, 2.0, 6.0, 'b1000000-0000-0000-0000-000000000002'),
-- Yogurt
('d1000000-0000-0000-0000-000000000004', 'LMF-YOG-001', 'Set Yogurt Plain 200g', 'Traditional set yogurt in clay pot', 'c1000000-0000-0000-0000-000000000002', 'units', 0.200, 65.00, 90.00, 400, 2000, 14, TRUE, 2.0, 6.0, 'b1000000-0000-0000-0000-000000000001'),
('d1000000-0000-0000-0000-000000000005', 'LMF-YOG-002', 'Strawberry Yogurt 100g', 'Fruit flavored stirred yogurt', 'c1000000-0000-0000-0000-000000000002', 'units', 0.100, 45.00, 65.00, 600, 3000, 21, TRUE, 2.0, 6.0, 'b1000000-0000-0000-0000-000000000001'),
('d1000000-0000-0000-0000-000000000006', 'LMF-YOG-003', 'Probiotic Yogurt 250g', 'Probiotic live culture yogurt', 'c1000000-0000-0000-0000-000000000002', 'units', 0.250, 120.00, 160.00, 200, 1000, 28, TRUE, 2.0, 4.0, 'b1000000-0000-0000-0000-000000000001'),
-- Cheese
('d1000000-0000-0000-0000-000000000007', 'LMF-CHS-001', 'Cheddar Cheese 250g', 'Aged cheddar cheese block', 'c1000000-0000-0000-0000-000000000003', 'units', 0.250, 580.00, 750.00, 150, 500, 90, TRUE, 2.0, 6.0, 'b1000000-0000-0000-0000-000000000002'),
('d1000000-0000-0000-0000-000000000008', 'LMF-CHS-002', 'Processed Cheese Slices 200g', 'Individual wrapped cheese slices', 'c1000000-0000-0000-0000-000000000003', 'units', 0.200, 420.00, 550.00, 200, 800, 60, TRUE, 2.0, 6.0, 'b1000000-0000-0000-0000-000000000002'),
-- Butter
('d1000000-0000-0000-0000-000000000009', 'LMF-BUT-001', 'Unsalted Butter 200g', 'Pure cream unsalted butter', 'c1000000-0000-0000-0000-000000000004', 'units', 0.200, 340.00, 430.00, 200, 1000, 60, TRUE, 2.0, 6.0, 'b1000000-0000-0000-0000-000000000001'),
('d1000000-0000-0000-0000-000000000010', 'LMF-BUT-002', 'Salted Butter 500g', 'Salted cooking butter 500g block', 'c1000000-0000-0000-0000-000000000004', 'units', 0.500, 800.00, 1050.00, 100, 500, 90, TRUE, 2.0, 6.0, 'b1000000-0000-0000-0000-000000000001'),
-- UHT
('d1000000-0000-0000-0000-000000000011', 'LMF-UHT-001', 'UHT Full Cream 1L', 'Long life full cream UHT milk', 'c1000000-0000-0000-0000-000000000005', 'units', 1.000, 195.00, 260.00, 1000, 5000, 270, FALSE, NULL, NULL, 'b1000000-0000-0000-0000-000000000003'),
('d1000000-0000-0000-0000-000000000012', 'LMF-UHT-002', 'UHT Skim Milk 1L', 'Long life skim UHT milk', 'c1000000-0000-0000-0000-000000000005', 'units', 1.000, 175.00, 235.00, 800, 4000, 270, FALSE, NULL, NULL, 'b1000000-0000-0000-0000-000000000003'),
-- Milk Powder
('d1000000-0000-0000-0000-000000000013', 'LMF-PWD-001', 'Full Cream Milk Powder 400g', 'Spray dried full cream milk powder', 'c1000000-0000-0000-0000-000000000006', 'units', 0.400, 680.00, 890.00, 500, 2000, 365, FALSE, NULL, NULL, 'b1000000-0000-0000-0000-000000000002'),
('d1000000-0000-0000-0000-000000000014', 'LMF-PWD-002', 'Skim Milk Powder 1kg', 'Low fat skim milk powder bulk', 'c1000000-0000-0000-0000-000000000006', 'units', 1.000, 1400.00, 1800.00, 300, 1000, 365, FALSE, NULL, NULL, 'b1000000-0000-0000-0000-000000000002'),
-- Ice Cream
('d1000000-0000-0000-0000-000000000015', 'LMF-ICE-001', 'Vanilla Ice Cream 500ml', 'Premium vanilla bean ice cream', 'c1000000-0000-0000-0000-000000000007', 'units', 0.500, 260.00, 350.00, 300, 1500, 180, TRUE, -18.0, -15.0, 'b1000000-0000-0000-0000-000000000001'),
-- Packaging
('d1000000-0000-0000-0000-000000000016', 'LMF-PKG-001', 'Tetra Pak 1L Blank', 'Unprinted 1L tetra pak cartons (case of 500)', 'c1000000-0000-0000-0000-000000000008', 'cases', 500.000, 4500.00, NULL, 200, 1000, NULL, FALSE, NULL, NULL, 'b1000000-0000-0000-0000-000000000003');

-- INVENTORY (current stock levels — some intentionally low to trigger alerts)
INSERT INTO inventory (product_id, warehouse_id, quantity_on_hand, quantity_reserved, lot_number, manufacture_date, expiry_date) VALUES
-- Colombo Central Warehouse
('d1000000-0000-0000-0000-000000000001', 'a1000000-0000-0000-0000-000000000001', 2450, 200, 'LOT-FM001-240501', '2026-05-01', '2026-06-08'),
('d1000000-0000-0000-0000-000000000002', 'a1000000-0000-0000-0000-000000000001', 380,  50,  'LOT-FM002-240503', '2026-05-03', '2026-06-10'),
('d1000000-0000-0000-0000-000000000003', 'a1000000-0000-0000-0000-000000000001', 85,   20,  'LOT-FM003-240503', '2026-05-03', '2026-06-10'),  -- LOW STOCK
('d1000000-0000-0000-0000-000000000004', 'a1000000-0000-0000-0000-000000000001', 1200, 100, 'LOT-YOG001-240501', '2026-05-01', '2026-06-15'),
('d1000000-0000-0000-0000-000000000005', 'a1000000-0000-0000-0000-000000000001', 2100, 300, 'LOT-YOG002-240502', '2026-05-02', '2026-06-23'),
('d1000000-0000-0000-0000-000000000006', 'a1000000-0000-0000-0000-000000000001', 150,  30,  'LOT-YOG003-240428', '2026-04-28', '2026-06-12'),  -- NEAR EXPIRY
('d1000000-0000-0000-0000-000000000007', 'a1000000-0000-0000-0000-000000000001', 320,  50,  'LOT-CHS001-240415', '2026-04-15', '2026-07-14'),
('d1000000-0000-0000-0000-000000000009', 'a1000000-0000-0000-0000-000000000001', 450,  80,  'LOT-BUT001-240420', '2026-04-20', '2026-06-19'),
('d1000000-0000-0000-0000-000000000011', 'a1000000-0000-0000-0000-000000000001', 8500, 500, 'LOT-UHT001-240301', '2026-03-01', '2026-11-22'),
('d1000000-0000-0000-0000-000000000013', 'a1000000-0000-0000-0000-000000000001', 1800, 200, 'LOT-PWD001-240101', '2026-01-01', '2026-12-31'),
('d1000000-0000-0000-0000-000000000015', 'a1000000-0000-0000-0000-000000000001', 95,   20,  'LOT-ICE001-240401', '2026-04-01', '2026-09-28'),  -- LOW STOCK
('d1000000-0000-0000-0000-000000000016', 'a1000000-0000-0000-0000-000000000001', 450,  100, 'LOT-PKG001-240301', '2026-03-01', NULL),
-- Kandy Regional Warehouse
('d1000000-0000-0000-0000-000000000001', 'a1000000-0000-0000-0000-000000000002', 1200, 150, 'LOT-FM001K-240502', '2026-05-02', '2026-06-09'),  -- EXPIRING SOON
('d1000000-0000-0000-0000-000000000004', 'a1000000-0000-0000-0000-000000000002', 650,  80,  'LOT-YOG001K-240501', '2026-05-01', '2026-05-15'),
('d1000000-0000-0000-0000-000000000011', 'a1000000-0000-0000-0000-000000000002', 3200, 200, 'LOT-UHT001K-240302', '2026-03-02', '2026-11-23'),
('d1000000-0000-0000-0000-000000000013', 'a1000000-0000-0000-0000-000000000002', 920,  100, 'LOT-PWD001K-240102', '2026-01-02', '2026-12-31'),
-- Galle Southern Hub
('d1000000-0000-0000-0000-000000000011', 'a1000000-0000-0000-0000-000000000003', 5100, 300, 'LOT-UHT001G-240303', '2026-03-03', '2026-11-24'),
('d1000000-0000-0000-0000-000000000013', 'a1000000-0000-0000-0000-000000000003', 600,  50,  'LOT-PWD001G-240103', '2026-01-03', '2026-12-31'),
('d1000000-0000-0000-0000-000000000012', 'a1000000-0000-0000-0000-000000000003', 2800, 200, 'LOT-UHT002G-240304', '2026-03-04', '2026-11-25'),
-- Port Logistics Hub
('d1000000-0000-0000-0000-000000000016', 'a1000000-0000-0000-0000-000000000005', 3200, 400, 'LOT-PKG001P-240215', '2026-02-15', NULL),
('d1000000-0000-0000-0000-000000000011', 'a1000000-0000-0000-0000-000000000005', 12000, 800, 'LOT-UHT001P-240301', '2026-03-01', '2026-11-22');

-- EXPIRY RECORDS (mirrors critical inventory)
INSERT INTO expiry_records (product_id, warehouse_id, lot_number, quantity, manufacture_date, expiry_date, status) VALUES
('d1000000-0000-0000-0000-000000000001', 'a1000000-0000-0000-0000-000000000001', 'LOT-FM001-240501',  2450, '2026-05-01', '2026-06-08', 'active'),
('d1000000-0000-0000-0000-0000-000000000002', 'a1000000-0000-0000-0000-000000000001', 'LOT-FM002-240503',  380,  '2026-05-03', '2026-06-10', 'active'),
('d1000000-0000-0000-0000-000000000006', 'a1000000-0000-0000-0000-000000000001', 'LOT-YOG003-240428', 150,  '2026-04-28', '2026-06-12', 'active'),
('d1000000-0000-0000-0000-000000000001', 'a1000000-0000-0000-0000-000000000002', 'LOT-FM001K-240502', 1200, '2026-05-02', '2026-06-09', 'active'),
('d1000000-0000-0000-0000-000000000003', 'a1000000-0000-0000-0000-000000000001', 'LOT-FM003-240503',  85,   '2026-05-03', '2026-06-10', 'active');

-- STOCK MOVEMENTS (recent history)
INSERT INTO stock_movements (product_id, warehouse_id, movement_type, quantity, quantity_before, quantity_after, lot_number, reference_type, performed_by, notes) VALUES
('d1000000-0000-0000-0000-000000000001', 'a1000000-0000-0000-0000-000000000001', 'receipt',     3000, 0,    3000, 'LOT-FM001-240501', 'purchase_order', 'Ruwan Perera', 'Morning delivery from Ambewela'),
('d1000000-0000-0000-0000-000000000001', 'a1000000-0000-0000-0000-000000000001', 'issue',       550,  3000, 2450, 'LOT-FM001-240501', 'sales_order',    'Dinesh Silva',  'Distribution to retail outlets'),
('d1000000-0000-0000-0000-000000000003', 'a1000000-0000-0000-0000-000000000001', 'receipt',     200,  0,    200,  'LOT-FM003-240503', 'purchase_order', 'Ruwan Perera', 'Toned milk delivery'),
('d1000000-0000-0000-0000-000000000003', 'a1000000-0000-0000-0000-000000000001', 'issue',       115,  200,  85,   'LOT-FM003-240503', 'sales_order',    'Dinesh Silva',  'Retail distribution — now below reorder point'),
('d1000000-0000-0000-0000-000000000006', 'a1000000-0000-0000-0000-000000000001', 'receipt',     500,  0,    500,  'LOT-YOG003-240428', 'purchase_order', 'Thilini F.',   'Probiotic yogurt batch receipt'),
('d1000000-0000-0000-0000-000000000006', 'a1000000-0000-0000-0000-000000000001', 'issue',       350,  500,  150,  'LOT-YOG003-240428', 'sales_order',    'Amal Silva',   'Supermarket bulk order'),
('d1000000-0000-0000-0000-000000000015', 'a1000000-0000-0000-0000-000000000001', 'receipt',     500,  0,    500,  'LOT-ICE001-240401', 'purchase_order', 'Ruwan Perera', 'Ice cream stock replenishment'),
('d1000000-0000-0000-0000-000000000015', 'a1000000-0000-0000-0000-000000000001', 'issue',       405,  500,  95,   'LOT-ICE001-240401', 'sales_order',    'Dinesh Silva',  'Hotel chain supply — below reorder');

-- PROCUREMENT ORDERS
INSERT INTO procurement_orders (id, order_number, supplier_id, warehouse_id, status, order_date, expected_delivery, total_value, notes, approved_by, created_by) VALUES
('e1000000-0000-0000-0000-000000000001', 'PO-2024-0521', 'b1000000-0000-0000-0000-000000000001', 'a1000000-0000-0000-0000-000000000001', 'approved', '2026-05-06', '2026-05-10', 1250000.00, 'Urgent restock for fresh milk and yogurt lines', 'Dinesh Jayawardena', 'Ruwan Perera'),
('e1000000-0000-0000-0000-000000000002', 'PO-2024-0522', 'b1000000-0000-0000-0000-000000000003', 'a1000000-0000-0000-0000-000000000001', 'dispatched', '2026-05-05', '2026-05-12', 4500000.00, 'Tetra pak bulk order Q2', 'Dinesh Jayawardena', 'Ruwan Perera'),
('e1000000-0000-0000-0000-000000000003', 'PO-2024-0523', 'b1000000-0000-0000-0000-000000000002', 'a1000000-0000-0000-0000-000000000002', 'submitted', '2026-05-08', '2026-05-15', 890000.00, 'Kandy regional milk powder restock', 'Thilini Fernando', 'Thilini Fernando');

INSERT INTO procurement_order_items (order_id, product_id, quantity_ordered, quantity_received, unit_cost) VALUES
('e1000000-0000-0000-0000-000000000001', 'd1000000-0000-0000-0000-000000000001', 3000, 0, 185.00),
('e1000000-0000-0000-0000-000000000001', 'd1000000-0000-0000-0000-000000000003', 1500, 0, 160.00),
('e1000000-0000-0000-0000-000000000001', 'd1000000-0000-0000-0000-000000000015', 500,  0, 260.00),
('e1000000-0000-0000-0000-000000000002', 'd1000000-0000-0000-0000-000000000016', 1000, 0, 4500.00),
('e1000000-0000-0000-0000-000000000003', 'd1000000-0000-0000-0000-000000000013', 500,  0, 680.00),
('e1000000-0000-0000-0000-000000000003', 'd1000000-0000-0000-0000-000000000014', 200,  0, 1400.00);

-- SHIPMENT TRACKING
INSERT INTO shipment_tracking (tracking_number, procurement_order_id, carrier, origin_location, destination_warehouse_id, shipment_date, estimated_arrival, status) VALUES
('SHP-LRL-240510-001', 'e1000000-0000-0000-0000-000000000001', 'Lanka Refrigerated Logistics', 'Ambewela Farm, Nuwara Eliya', 'a1000000-0000-0000-0000-000000000001', '2026-05-09', '2026-05-10', 'in_transit'),
('SHP-LRL-240512-002', 'e1000000-0000-0000-0000-000000000002', 'Lanka Refrigerated Logistics', 'Ekala Industrial Zone, Colombo', 'a1000000-0000-0000-0000-000000000001', '2026-05-09', '2026-05-12', 'in_transit');

-- USERS (password_hash is bcrypt of 'Password123!' for demo purposes)
INSERT INTO users (email, password_hash, full_name, role, warehouse_id, is_active) VALUES
('admin@lankamlk.lk',    '$2b$12$ebqq5rS3fJwwuyQT4BwAVOV.DiqoEzjz8MlC4jyxqvXueL6YmaVPq', 'Dinesh Jayawardena', 'admin',   NULL,                                         TRUE),
('manager@lankamlk.lk',  '$2b$12$ebqq5rS3fJwwuyQT4BwAVOV.DiqoEzjz8MlC4jyxqvXueL6YmaVPq', 'Ruwan Perera',       'manager', 'a1000000-0000-0000-0000-000000000001', TRUE),
('analyst@lankamlk.lk',  '$2b$12$ebqq5rS3fJwwuyQT4BwAVOV.DiqoEzjz8MlC4jyxqvXueL6YmaVPq', 'Thilini Fernando',   'analyst', NULL,                                         TRUE),
('viewer@lankamlk.lk',   '$2b$12$ebqq5rS3fJwwuyQT4BwAVOV.DiqoEzjz8MlC4jyxqvXueL6YmaVPq', 'Amal Silva',         'viewer',  'a1000000-0000-0000-0000-000000000003', TRUE);

-- WAREHOUSE LOGS
INSERT INTO warehouse_logs (warehouse_id, log_type, severity, message, details) VALUES
('a1000000-0000-0000-0000-000000000001', 'temperature_alert', 'warning', 'Cold storage zone B temperature rose to 8.2°C — above threshold', '{"zone": "B", "temp": 8.2, "threshold": 8.0}'),
('a1000000-0000-0000-0000-000000000001', 'inspection', 'info', 'Daily inventory count completed for fresh milk section', '{"counted_by": "Ruwan Perera", "discrepancies": 0}'),
('a1000000-0000-0000-0000-000000000002', 'temperature_alert', 'critical', 'Cold storage power fluctuation detected — temperature rising', '{"zone": "A", "temp": 9.1, "threshold": 8.0, "action": "backup_power_engaged"}');
