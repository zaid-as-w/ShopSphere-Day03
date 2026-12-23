# ShopSphere — Client Demo Script (5–7 Minutes)

## Opening (0:00 – 0:45)
- Introduce **ShopSphere – Unified E-Commerce Data Integration Platform** (HCLTech Model Hackathon – Day 03).
- State the business problem: disconnected Website Orders, Mobile Orders, Customer Master, Product Master, Payments, and Deliveries causing duplicates, product ID mismatches, unlinked payments, and no single sales report.
- Highlight the portable architecture: Python 3 + Pandas + SQLite (`shopsphere.db`) + Streamlit + Matplotlib.

## Step 1: Source Data & Profiling (0:45 – 1:45)
- Show `data/source/` (6 CSVs, 274 raw records) and open `reports/dashboard_screenshots/01_source_data_profiling.png` or `reports/source_data_profiling.txt`.
- Point out intentional complications: duplicates in every file, mixed date formats, negative price on `WEB1037`, missing customer refs, invalid product codes (`PROD999`, `ITEM999`), orphan payments (`WEB9999`, `MOB8888`).

## Step 2: Mapping, Cleaning & Unified Dataset (1:45 – 2:45)
- Walk through `mapping/product_mapping.csv` (`ITEM501 -> PROD101`) and `mapping/customer_mapping.py` (mobile/email matching without merging distinct *Priya Nair* customers).
- Show `reports/data_quality_report.csv` and `data/processed/unified_orders.csv` (79 unique orders with `source_system` retained).

## Step 3: Central SQLite Database & Incremental Load (2:45 – 3:45)
- Run `python integration/integrate_data.py` live to demonstrate idempotency: `Seen=288 | Inserted=0 | Updated=0 | Skipped=288`.
- Run `python integration/validation.py` showing **PASSED** across foreign keys, duplicate prevention, indexes, ETL metadata, and product mapping.

## Step 4: Business Intelligence Reports (3:45 – 4:45)
- Highlight `analysis/sql_queries.sql` (all 18 SQLite queries) and show `reports/revenue_report.csv`, `reports/top_products.csv`, `reports/top_customers.csv`, and `04_business_analysis_results.png`.
- Note peak November–December revenue trend and low-stock high-demand SKUs.

## Step 5: Order Reconciliation Engine (4:45 – 5:30)
- Show `reports/reconciliation_report.csv` (17 real exceptions across all 6 rules):
  - 3 missing payments, 2 orphan payments, 3 amount mismatches (including ₹5,000 vs ₹4,500 on `WEB1010`), 4 cancelled orders still marked paid, 3 paid orders missing delivery, 2 cancelled orders marked delivered.

## Step 6: Management Dashboard & Acceptance Tests (5:30 – 6:45)
- Run `streamlit run dashboard/app.py` (or show `06_management_dashboard_overview.png`) and demonstrate interactive filtering by Date, Source System, City, Category, and Order Status.
- Run `python -m unittest discover -s tests -v` showing **7/7 Acceptance Tests PASSED** in under 1 second.

## Closing (6:45 – 7:00)
- Recap team contributions (Members 1–5), GitHub branching & PR workflow, and business value: single source of truth, automated exception detection, zero duplicate loads, and executive-ready analytics.
