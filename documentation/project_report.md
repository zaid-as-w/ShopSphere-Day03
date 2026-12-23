# ShopSphere – Unified E-Commerce Data Integration Platform
## Comprehensive Project Report (HCLTech Model Hackathon – Day 03)

---

### 1. Project Introduction
**ShopSphere** is a centralized E-Commerce Data Integration Platform designed for the HCLTech Model Hackathon – Day 03 challenge. It unifies six disconnected operational datasets—Website Orders, Mobile Application Orders, Customer Master, Product Master, Payment Transactions, and Delivery Information—into a single relational SQLite database (`shopsphere.db`) powering business intelligence, automated order reconciliation, and an interactive executive dashboard.

### 2. Problem Statement
ShopSphere operates multiple sales and fulfillment channels with isolated schemas and no central governance:
- Customers are referenced by `customer_id` on the website and raw `customer_mobile` on mobile.
- Identical products use different codes (`PROD101` vs `ITEM501`).
- Duplicate records, mixed date formats, negative prices, and inconsistent statuses distort reporting.
- Payments and deliveries fall out of sync with orders (mismatched amounts, orphan payments, cancelled orders still paid, paid orders without deliveries).
- Management lacks a consolidated, trustworthy sales and reconciliation view.

### 3. Objectives
1. Profile all six source systems to quantify record counts, types, nulls, duplicates, and anomalies.
2. Map, standardize, and deduplicate records into a unified orders dataset retaining `source_system`.
3. Build a normalized SQLite central database (`shopsphere.db`) with primary keys, foreign keys, constraints, and indexes.
4. Implement idempotent incremental ETL loading with SHA-256 change detection.
5. Execute 18 SQLite business intelligence queries and export stakeholder-ready CSV reports.
6. Build an automated 6-rule Order Reconciliation Engine.
7. Deliver an interactive Streamlit management dashboard with 5 filters.
8. Validate the platform against all 7 official acceptance tests.

### 4. Existing System
Separate CSV exports per channel with manual spreadsheet reconciliation, causing slow monthly reporting, undetected payment discrepancies, and no referential integrity.

### 5. Proposed System
An automated, reproducible Python + SQLite ETL pipeline (`run_pipeline.py`) that ingests, profiles, maps, cleans, validates, reconciles, and visualizes all e-commerce data end-to-end on any standard Windows or Linux machine.

### 6. Technology Stack
- **Language:** Python 3.13
- **Database:** SQLite 3 (`database/shopsphere.db`, adapted from MySQL specification for zero-server portability)
- **Data Processing:** Pandas
- **Dashboard & Charts:** Streamlit + Matplotlib (adapted from Power BI/Excel specification)
- **Excel Progress Tracking:** OpenPyXL
- **Testing:** Python `unittest`
- **Version Control:** Git & GitHub (`https://github.com/zaid-as-w/ShopSphere-Day03`)

### 7. System Architecture Diagram
See [architecture.md](architecture.md) for the complete Mermaid architecture diagram covering Sources → Profiling → Mapping/Cleaning → SQLite Central DB → BI Analysis & Reconciliation → Streamlit Dashboard.

### 8. Data Flow Diagram
See [architecture.md](architecture.md#2-end-to-end-data-flow).

### 9. Database Schema Diagram
See [database_design.md](database_design.md) for the full Mermaid Entity-Relationship Diagram.

### 10. Source Data Description (Synthetic Hackathon Datasets)
All 6 CSV files in `data/source/` are **synthetic datasets** engineered to match the exact official PDF column specifications (274 total raw rows):
- `website_orders.csv`: 43 rows (`website_order_id, customer_id, product_id, order_date, quantity, unit_price, order_status`)
- `mobile_orders.csv`: 38 rows (`mobile_order_id, customer_mobile, item_code, purchase_date, item_quantity, selling_price, status`)
- `customers.csv`: 25 rows (`customer_id, customer_name, email, mobile_number, city, registration_date`)
- `products.csv`: 21 rows (`product_id, product_name, category, brand, unit_price, stock_quantity`)
- `payments.csv`: 79 rows (`payment_id, order_reference, payment_date, payment_method, payment_amount, payment_status`)
- `deliveries.csv`: 68 rows (`delivery_id, order_reference, courier_partner, dispatch_date, delivery_date, delivery_status`)

### 11. Data Profiling Methodology (Stage 01)
`profiling/profile_data.py` loads all raw CSVs as strings so formatting anomalies are preserved, infers logical types, detects regex date format variations (`YYYY-MM-DD`, `DD/MM/YYYY`, `YYYY/MM/DD`, `DD-Mon-YYYY`), flags negative/non-numeric amounts, counts duplicates, and performs cross-dataset referential checks. Outputs: `reports/source_data_profiling.csv` and `reports/source_data_profiling.txt`.

### 12. Data Mapping Methodology (Stage 02)
See [data_mapping.md](data_mapping.md). Key highlights:
- `WEBxxxx` / `MOBxxxx` -> `ORD-WEB-WEBxxxx` / `ORD-MOB-MOBxxxx`
- `ITEM501`..`ITEM520` -> `PROD101`..`PROD120` via `mapping/product_mapping.csv`
- Deterministic customer matching strictly by ID, standardized 10-digit mobile, or email (never name alone).

### 13. Data Cleaning Methodology (Stage 03)
`cleaning/clean_data.py` deduplicates every dataset by its business key (removing 6 confirmed duplicates across the 6 files), standardizes dates/mobiles/statuses, converts negative price on `WEB1037` (`-1499` -> `1499`) with an audit flag, preserves missing/invalid FKs as `NULL` with explicit `data_quality_flag` values, and exports `data/processed/unified_orders.csv` (79 unique orders) plus `reports/data_quality_report.csv`.

### 14. Database Design (Stage 04)
10 SQLite tables (`Customers`, `Products`, `Product_Mapping`, `Orders`, `Order_Items`, `Payments`, `Deliveries`, `ETL_Metadata`, `ETL_Load_Log`, `Source_Record_Checksums`) with `PRAGMA foreign_keys = ON`, `CHECK` constraints, `UNIQUE(source_system, source_order_id)`, and 19 performance indexes. Verified idempotency: Run 1 inserted 288 rows; Run 2 skipped all 288 unchanged rows (`Inserted=0 | Updated=0 | Skipped=288`).

### 15. Business Analysis (Stage 05)
All 18 SQLite queries in `analysis/sql_queries.sql` execute cleanly via `analysis/business_analysis.py`. Key verified highlights:
- **Monthly Revenue Trend (7 months, Jun–Dec 2026):** Grew from **₹29,398** (Jun) to **₹53,597** (Dec).
- **Top 3 Products by Revenue:**
  1. Running Sports Shoes (`PROD110`) — 9 units, **₹31,500**
  2. Wireless Bluetooth Headphones (`PROD101`) — 12 units, **₹30,000**
  3. Smart Fitness Watch (`PROD102`) — 6 units, **₹25,200**
- **Top 3 Customers by Purchase Value:**
  1. Aarav Sharma (`CUST001`, Bengaluru) — 6 orders, **₹24,500**
  2. Rohan Verma (`CUST003`, Delhi) — 5 orders, **₹20,798**
  3. Meera Joshi (`CUST010`, Mumbai) — 4 orders, **₹16,100**

### 16. Order Reconciliation (Stage 06)
`reconciliation/reconciliation_engine.py` identified **17 real open exceptions** across all 6 required checks:
- `CANCELLED_ORDER_PAID`: 4
- `PAYMENT_AMOUNT_MISMATCH`: 3 (including `WEB1010`: ₹5,000 order vs ₹4,500 payment = ₹500 difference)
- `MISSING_DELIVERY_FOR_PAID_ORDER`: 3
- `MISSING_PAYMENT`: 3
- `ORPHAN_PAYMENT`: 2 (`WEB9999`, `MOB8888`)
- `DELIVERED_BUT_CANCELLED`: 2 (`WEB1025`, `MOB2030`)

### 17. Dashboard Explanation (Stage 07)
`dashboard/app.py` (Streamlit) + `dashboard/charts.py` (Matplotlib) renders KPI cards (Total Orders, Total Revenue, Customers, Products, Reconciliation Issues), Website vs Mobile comparison, Monthly Revenue Trend, Top-Selling Products, Category Performance, Payment & Delivery Status donuts, City Sales, Customer Purchase table, and interactive Reconciliation Exceptions explorer—all dynamically filtered by **Date, Source System, City, Product Category, and Order Status**.

### 18. Acceptance Test Results
Executed via `python tests/run_tests_and_report.py` (`reports/testing_report.txt`, `reports/test_results.csv`):
- **7/7 tests PASSED** (0 failures, 0 errors, 0.808s):
  1. `test_01_customer_matching` — PASS
  2. `test_02_product_mapping` — PASS
  3. `test_03_duplicate_orders_prevention` — PASS
  4. `test_04_payment_mismatch_detection` — PASS
  5. `test_05_missing_delivery_record` — PASS
  6. `test_06_cancelled_order_with_success_payment` — PASS
  7. `test_07_incremental_data_loading` — PASS

### 19. Individual Member Contributions
See [individual_contributions.md](individual_contributions.md) and `progress/ShopSphere_Daily_Progress_23-12-2026.xlsx`.

### 20. Challenges and Solutions
- **Preventing false customer merges:** Restricted matching strictly to ID, normalized 10-digit mobile, and email (never name alone).
- **Preserving anomaly rows under FK integrity:** Used nullable FKs on unresolved references so orphan payments and missing-customer orders remain auditable.
- **Idempotent incremental loads:** Added `Source_Record_Checksums` SHA-256 hashing alongside SQLite UPSERT so unchanged records are skipped.

### 21. Future Enhancements
- Automated hourly ingestion scheduler & REST API webhook connectors.
- Support for multi-item carts per order directly from mobile/web JSON payloads.
- Automated refund & courier escalation notifications triggered by the reconciliation engine.
- Cloud migration path (PostgreSQL / RDS + containerized Streamlit deployment).

### 22. Execution Instructions
```bash
pip install -r requirements.txt
python run_pipeline.py
streamlit run dashboard/app.py
```
