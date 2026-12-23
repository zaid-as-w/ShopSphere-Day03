# ShopSphere — Individual Member Contributions & GitHub Workflow

Repository URL: `https://github.com/zaid-as-w/ShopSphere-Day03`

> Replace `[MEMBER_X_NAME]`, `[MEMBER_X_HCL_ID]`, and `[MEMBER_X_COLLEGE_ID]` with real student details before final submission.

---

## Member 1 — Project Architecture, Database & Integration
- **Student Name / HCL ID / College ID:** `[MEMBER_1_NAME]` / `[MEMBER_1_HCL_ID]` / `[MEMBER_1_COLLEGE_ID]`
- **Branch:** `main`
- **Owned Files:**
  - `database/schema.sql`, `database/db_connection.py`, `database/init_db.py`
  - `integration/integrate_data.py`, `integration/validation.py`
  - `run_pipeline.py`, `README.md`, `requirements.txt`, `.gitignore`
  - `tests/`, `documentation/`, `progress/`, `member_contributions/member1/README.md`
- **Commit / Merge Role:** Initializes `main`, reviews and merges PRs from Members 2–5, runs final end-to-end validation.

## Member 2 — Source Data Discovery & Data Profiling
- **Student Name / HCL ID / College ID:** `[MEMBER_2_NAME]` / `[MEMBER_2_HCL_ID]` / `[MEMBER_2_COLLEGE_ID]`
- **Branch:** `feature/data-profiling`
- **ZIP Package:** `ShopSphere_Member2.zip`
- **Owned Files:** `data/source/*.csv` (6 files), `profiling/profile_data.py`, `profiling/generate_profile_report.py`, `reports/source_data_profiling.csv`, `reports/source_data_profiling.txt`, `member_contributions/member2/README.md`
- **Exact Git Commands:**
```bash
git clone https://github.com/zaid-as-w/ShopSphere-Day03.git
cd ShopSphere-Day03
git checkout main
git pull origin main
git checkout -b feature/data-profiling
# Copy extracted ZIP contents into this repository root (keeping paths)
git add .
git commit -m "feat: add source datasets and data profiling module"
git push -u origin feature/data-profiling
```

## Member 3 — Data Mapping, Cleaning & Transformation
- **Student Name / HCL ID / College ID:** `[MEMBER_3_NAME]` / `[MEMBER_3_HCL_ID]` / `[MEMBER_3_COLLEGE_ID]`
- **Branch:** `feature/data-cleaning-mapping`
- **ZIP Package:** `ShopSphere_Member3.zip`
- **Owned Files:** `mapping/data_mapping.py`, `mapping/product_mapping.csv`, `mapping/customer_mapping.py`, `cleaning/clean_data.py`, `cleaning/transform_data.py`, `data/processed/unified_orders.csv`, `reports/data_quality_report.csv`, `member_contributions/member3/README.md`
- **Exact Git Commands:**
```bash
git clone https://github.com/zaid-as-w/ShopSphere-Day03.git
cd ShopSphere-Day03
git checkout main
git pull origin main
git checkout -b feature/data-cleaning-mapping
# Copy extracted ZIP contents into this repository root (keeping paths)
git add .
git commit -m "feat: add data mapping, cleaning and unified orders pipeline"
git push -u origin feature/data-cleaning-mapping
```

## Member 4 — Business Analysis & Reporting
- **Student Name / HCL ID / College ID:** `[MEMBER_4_NAME]` / `[MEMBER_4_HCL_ID]` / `[MEMBER_4_COLLEGE_ID]`
- **Branch:** `feature/business-analysis`
- **ZIP Package:** `ShopSphere_Member4.zip`
- **Owned Files:** `analysis/sql_queries.sql`, `analysis/business_analysis.py`, `reports/business_analysis_report.csv`, `reports/revenue_report.csv`, `reports/top_products.csv`, `reports/top_customers.csv`, `member_contributions/member4/README.md`
- **Exact Git Commands:**
```bash
git clone https://github.com/zaid-as-w/ShopSphere-Day03.git
cd ShopSphere-Day03
git checkout main
git pull origin main
git checkout -b feature/business-analysis
# Copy extracted ZIP contents into this repository root (keeping paths)
git add .
git commit -m "feat: add 18 SQLite business analysis queries and reports"
git push -u origin feature/business-analysis
```

## Member 5 — Order Reconciliation & Management Dashboard
- **Student Name / HCL ID / College ID:** `[MEMBER_5_NAME]` / `[MEMBER_5_HCL_ID]` / `[MEMBER_5_COLLEGE_ID]`
- **Branch:** `feature/reconciliation-dashboard`
- **ZIP Package:** `ShopSphere_Member5.zip`
- **Owned Files:** `reconciliation/reconciliation_engine.py`, `reconciliation/generate_reconciliation_report.py`, `dashboard/app.py`, `dashboard/charts.py`, `dashboard/generate_screenshots.py`, `reports/reconciliation_report.csv`, `reports/dashboard_screenshots/`, `member_contributions/member5/README.md`
- **Exact Git Commands:**
```bash
git clone https://github.com/zaid-as-w/ShopSphere-Day03.git
cd ShopSphere-Day03
git checkout main
git pull origin main
git checkout -b feature/reconciliation-dashboard
# Copy extracted ZIP contents into this repository root (keeping paths)
git add .
git commit -m "feat: add order reconciliation engine and Streamlit dashboard"
git push -u origin feature/reconciliation-dashboard
```

---

## How to Create a Pull Request on GitHub

> **Important:** Running `git push -u origin <branch>` uploads your branch to GitHub — it does **not** automatically create a Pull Request.

1. Open `https://github.com/zaid-as-w/ShopSphere-Day03` in your browser.
2. Click the yellow banner **"Compare & pull request"** (or go to **Pull requests → New pull request**).
3. Set **base:** `main` and **compare:** `<your-feature-branch>`.
4. Add a concise title and summary of your completed module and test output.
5. Click **Create pull request**.
6. Wait for **Member 1** to review, verify tests, and merge into `main`.
