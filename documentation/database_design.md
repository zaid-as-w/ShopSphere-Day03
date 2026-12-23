# ShopSphere — Central SQLite Database Design

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
    CUSTOMERS ||--o{ ORDERS : places
    ORDERS ||--|{ ORDER_ITEMS : contains
    PRODUCTS ||--o{ ORDER_ITEMS : references
    PRODUCTS ||--o{ PRODUCT_MAPPING : aliases
    ORDERS ||--o{ PAYMENTS : paid_by
    ORDERS ||--o{ DELIVERIES : fulfilled_by

    CUSTOMERS {
        TEXT customer_id PK
        TEXT customer_name
        TEXT email
        TEXT mobile_number
        TEXT city
        TEXT registration_date
        TEXT source_system
    }
    PRODUCTS {
        TEXT product_id PK
        TEXT product_name
        TEXT category
        TEXT brand
        REAL unit_price
        INTEGER stock_quantity
    }
    PRODUCT_MAPPING {
        TEXT source_code PK
        TEXT source_system
        TEXT product_id FK
        TEXT notes
    }
    ORDERS {
        TEXT order_id PK
        TEXT source_order_id
        TEXT source_system
        TEXT customer_id FK
        TEXT raw_customer_ref
        TEXT order_date
        TEXT order_status
        REAL total_amount
        TEXT data_quality_flag
    }
    ORDER_ITEMS {
        INTEGER order_item_id PK
        TEXT order_id FK
        TEXT product_id FK
        TEXT raw_product_ref
        INTEGER quantity
        REAL unit_price
        REAL line_total
    }
    PAYMENTS {
        TEXT payment_id PK
        TEXT order_reference
        TEXT order_id FK
        TEXT payment_date
        TEXT payment_method
        REAL payment_amount
        TEXT payment_status
    }
    DELIVERIES {
        TEXT delivery_id PK
        TEXT order_reference
        TEXT order_id FK
        TEXT courier_partner
        TEXT dispatch_date
        TEXT delivery_date
        TEXT delivery_status
    }
```

## 2. Operational ETL Tables (Incremental Loading Support)

| Table | Purpose |
|---|---|
| `ETL_Metadata` | Tracks `job_name`, `last_successful_load`, source hash, and inserted/updated/skipped counts |
| `ETL_Load_Log` | Append-only audit log recording every ETL execution |
| `Source_Record_Checksums` | Per-entity, per-key SHA-256 hash enabling true change-data-capture (skipping unchanged records) |

## 3. Foreign Key & Integrity Controls

- `PRAGMA foreign_keys = ON;` enforced on every connection in `database/db_connection.py`.
- `UNIQUE (source_system, source_order_id)` prevents duplicate order insertion.
- `CHECK` constraints enforce valid enums (`WEBSITE`/`MOBILE`, order/payment/delivery statuses) and non-negative prices/quantities.
- Nullable FKs on `Orders.customer_id`, `Order_Items.product_id`, `Payments.order_id`, and `Deliveries.order_id` allow preserving raw anomaly records (missing customer, invalid product, orphan payments) for transparent audit & reconciliation instead of silently dropping revenue-affecting rows.

## 4. Database Indexes

19 explicit `idx_*` indexes cover customer mobile/email/city, product category/mapping, order customer/date/source/status/source_ref, order items order/product, payment order_id/order_ref/status/method, and delivery order_id/order_ref/status.

## 5. Adaptation Note (MySQL -> SQLite)

The hackathon PDF specifies MySQL (`ShopSphere_Ecommerce_DB`). This implementation uses SQLite (`database/shopsphere.db`) using Python's built-in `sqlite3` so anyone can run the entire platform locally on Windows or Linux with zero server installation.
