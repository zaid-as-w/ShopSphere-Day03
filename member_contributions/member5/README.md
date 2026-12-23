# Member 5 — Order Reconciliation & Management Dashboard

- **Role:** Reconciliation & BI Dashboard Developer
- **GitHub Branch:** `feature/reconciliation-dashboard`
- **Repository:** `https://github.com/zaid-as-w/ShopSphere-Day03`

## Responsibilities
1. Build the 6-rule Order Reconciliation Engine (`reconciliation/reconciliation_engine.py`).
2. Generate `reports/reconciliation_report.csv` with Order ID, Issue Type, Expected/Actual Value, Description, and Status.
3. Build the interactive Streamlit Management Dashboard (`dashboard/app.py`, `dashboard/charts.py`) featuring KPI cards, charts, and all 5 filters (Date, Source System, City, Product Category, Order Status).
4. Generate dashboard & pipeline screenshots in `reports/dashboard_screenshots/`.

## Owned Files & Exact Destination Paths
- `reconciliation/reconciliation_engine.py`
- `reconciliation/generate_reconciliation_report.py`
- `dashboard/app.py`
- `dashboard/charts.py`
- `dashboard/generate_screenshots.py`
- `reports/reconciliation_report.csv`
- `reports/dashboard_screenshots/*.png`
- `member_contributions/member5/README.md`

## Installation, Execution & Testing
Prerequisite: `database/shopsphere.db` populated by Member 1's `integration/integrate_data.py`.
```bash
pip install -r requirements.txt
python reconciliation/reconciliation_engine.py
python dashboard/generate_screenshots.py
python -m unittest tests/test_acceptance.py -k "mismatch or missing_delivery or cancelled"
streamlit run dashboard/app.py
```

## Integration Instructions (Git + Pull Request)
```bash
git clone https://github.com/zaid-as-w/ShopSphere-Day03.git
cd ShopSphere-Day03
git checkout main
git pull origin main
git checkout -b feature/reconciliation-dashboard
# Copy all files from this ZIP into the cloned repository root (preserving folders)
git add .
git commit -m "feat: add order reconciliation engine and Streamlit dashboard"
git push -u origin feature/reconciliation-dashboard
```
> **Note:** Pushing a branch does **not** automatically create a Pull Request. Open `https://github.com/zaid-as-w/ShopSphere-Day03`, click **Compare & pull request** (`base: main` <- `compare: feature/reconciliation-dashboard`), submit the PR, and wait for Member 1 to review and merge.
