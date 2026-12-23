-- ============================================================================
-- ShopSphere E-Commerce Data Integration Platform
-- Central SQLite Database Schema (shopsphere.db)
-- Author: Member 1 (Project Architecture, Database & Integration)
-- ============================================================================
-- Note: Adapted from MySQL specification (ShopSphere_Ecommerce_DB) to SQLite
-- for zero-server local portability while preserving relational integrity.
-- ============================================================================

PRAGMA foreign_keys = ON;

-- 1. Customers Master Table
CREATE TABLE IF NOT EXISTS Customers (
    customer_id        TEXT PRIMARY KEY,
    customer_name      TEXT NOT NULL,
    email              TEXT,
    mobile_number      TEXT,
    city               TEXT,
    registration_date  TEXT,
    source_system      TEXT DEFAULT 'MASTER',
    updated_at         TEXT DEFAULT (datetime('now'))
);

-- 2. Products Master Table
CREATE TABLE IF NOT EXISTS Products (
    product_id         TEXT PRIMARY KEY,
    product_name       TEXT NOT NULL,
    category           TEXT NOT NULL,
    brand              TEXT,
    unit_price         REAL NOT NULL CHECK (unit_price >= 0),
    stock_quantity     INTEGER NOT NULL DEFAULT 0 CHECK (stock_quantity >= 0),
    updated_at         TEXT DEFAULT (datetime('now'))
);

-- 3. Product Cross-System Mapping Table
CREATE TABLE IF NOT EXISTS Product_Mapping (
    source_code        TEXT PRIMARY KEY,
    source_system      TEXT NOT NULL,
    product_id         TEXT NOT NULL,
    notes              TEXT,
    FOREIGN KEY (product_id) REFERENCES Products(product_id)
        ON UPDATE CASCADE ON DELETE RESTRICT
);

-- 4. Orders Table (Unified from Website + Mobile)
CREATE TABLE IF NOT EXISTS Orders (
    order_id           TEXT PRIMARY KEY,
    source_order_id    TEXT NOT NULL,
    source_system      TEXT NOT NULL CHECK (source_system IN ('WEBSITE', 'MOBILE')),
    customer_id        TEXT,
    raw_customer_ref   TEXT,
    order_date         TEXT NOT NULL,
    order_status       TEXT NOT NULL CHECK (
                           order_status IN ('PLACED', 'CONFIRMED', 'SHIPPED', 'DELIVERED', 'CANCELLED', 'RETURNED')
                       ),
    total_amount       REAL NOT NULL CHECK (total_amount >= 0),
    data_quality_flag  TEXT DEFAULT 'OK',
    updated_at         TEXT DEFAULT (datetime('now')),
    UNIQUE (source_system, source_order_id),
    FOREIGN KEY (customer_id) REFERENCES Customers(customer_id)
        ON UPDATE CASCADE ON DELETE SET NULL
);

-- 5. Order Line Items Table
CREATE TABLE IF NOT EXISTS Order_Items (
    order_item_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id           TEXT NOT NULL,
    product_id         TEXT,
    raw_product_ref    TEXT NOT NULL,
    quantity           INTEGER NOT NULL CHECK (quantity > 0),
    unit_price         REAL NOT NULL CHECK (unit_price >= 0),
    line_total         REAL NOT NULL CHECK (line_total >= 0),
    UNIQUE (order_id, raw_product_ref),
    FOREIGN KEY (order_id) REFERENCES Orders(order_id)
        ON UPDATE CASCADE ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES Products(product_id)
        ON UPDATE CASCADE ON DELETE SET NULL
);

-- 6. Payments Table
CREATE TABLE IF NOT EXISTS Payments (
    payment_id         TEXT PRIMARY KEY,
    order_reference    TEXT NOT NULL,
    order_id           TEXT,
    payment_date       TEXT,
    payment_method     TEXT,
    payment_amount     REAL NOT NULL CHECK (payment_amount >= 0),
    payment_status     TEXT NOT NULL CHECK (
                           payment_status IN ('SUCCESS', 'FAILED', 'PENDING', 'REFUNDED')
                       ),
    updated_at         TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (order_id) REFERENCES Orders(order_id)
        ON UPDATE CASCADE ON DELETE SET NULL
);

-- 7. Deliveries Table
CREATE TABLE IF NOT EXISTS Deliveries (
    delivery_id        TEXT PRIMARY KEY,
    order_reference    TEXT NOT NULL,
    order_id           TEXT,
    courier_partner    TEXT,
    dispatch_date      TEXT,
    delivery_date      TEXT,
    delivery_status    TEXT NOT NULL CHECK (
                           delivery_status IN ('PENDING', 'DISPATCHED', 'IN_TRANSIT', 'DELIVERED', 'RETURNED', 'CANCELLED', 'FAILED')
                       ),
    updated_at         TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (order_id) REFERENCES Orders(order_id)
        ON UPDATE CASCADE ON DELETE SET NULL
);

-- 8. ETL Metadata Table (Incremental Load Tracking)
CREATE TABLE IF NOT EXISTS ETL_Metadata (
    job_name             TEXT PRIMARY KEY,
    last_successful_load TEXT,
    last_source_hash     TEXT,
    records_processed    INTEGER DEFAULT 0,
    records_inserted     INTEGER DEFAULT 0,
    records_updated      INTEGER DEFAULT 0,
    records_skipped      INTEGER DEFAULT 0,
    status               TEXT,
    updated_at           TEXT DEFAULT (datetime('now'))
);

-- 9. ETL Load Audit Log
CREATE TABLE IF NOT EXISTS ETL_Load_Log (
    log_id             INTEGER PRIMARY KEY AUTOINCREMENT,
    job_name           TEXT NOT NULL,
    run_timestamp      TEXT NOT NULL,
    records_seen       INTEGER DEFAULT 0,
    records_inserted   INTEGER DEFAULT 0,
    records_updated    INTEGER DEFAULT 0,
    records_skipped    INTEGER DEFAULT 0,
    notes              TEXT
);

-- 10. Source Record Checksums (Change Data Capture for Incremental Loads)
CREATE TABLE IF NOT EXISTS Source_Record_Checksums (
    entity_type        TEXT NOT NULL,
    record_key         TEXT NOT NULL,
    record_hash        TEXT NOT NULL,
    last_loaded_at     TEXT NOT NULL,
    PRIMARY KEY (entity_type, record_key)
);

-- ============================================================================
-- Performance Indexes
-- ============================================================================
CREATE INDEX IF NOT EXISTS idx_customers_mobile       ON Customers(mobile_number);
CREATE INDEX IF NOT EXISTS idx_customers_email        ON Customers(email);
CREATE INDEX IF NOT EXISTS idx_customers_city         ON Customers(city);

CREATE INDEX IF NOT EXISTS idx_products_category      ON Products(category);
CREATE INDEX IF NOT EXISTS idx_product_mapping_pid    ON Product_Mapping(product_id);

CREATE INDEX IF NOT EXISTS idx_orders_customer        ON Orders(customer_id);
CREATE INDEX IF NOT EXISTS idx_orders_date            ON Orders(order_date);
CREATE INDEX IF NOT EXISTS idx_orders_source          ON Orders(source_system);
CREATE INDEX IF NOT EXISTS idx_orders_status          ON Orders(order_status);
CREATE INDEX IF NOT EXISTS idx_orders_source_ref      ON Orders(source_order_id);

CREATE INDEX IF NOT EXISTS idx_order_items_order      ON Order_Items(order_id);
CREATE INDEX IF NOT EXISTS idx_order_items_product    ON Order_Items(product_id);

CREATE INDEX IF NOT EXISTS idx_payments_order_id      ON Payments(order_id);
CREATE INDEX IF NOT EXISTS idx_payments_order_ref     ON Payments(order_reference);
CREATE INDEX IF NOT EXISTS idx_payments_status        ON Payments(payment_status);
CREATE INDEX IF NOT EXISTS idx_payments_method        ON Payments(payment_method);

CREATE INDEX IF NOT EXISTS idx_deliveries_order_id    ON Deliveries(order_id);
CREATE INDEX IF NOT EXISTS idx_deliveries_order_ref   ON Deliveries(order_reference);
CREATE INDEX IF NOT EXISTS idx_deliveries_status      ON Deliveries(delivery_status);
