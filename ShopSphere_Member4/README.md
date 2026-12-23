# Member 4 — Business Analysis & Reporting

- **Role:** Business Intelligence & SQL Analyst
- **GitHub Branch:** `feature/business-analysis`
- **Repository:** `https://github.com/zaid-as-w/ShopSphere-Day03`

## Responsibilities
1. Author all 18 SQLite-compatible BI SQL queries in `analysis/sql_queries.sql`.
2. Implement `analysis/business_analysis.py` to execute queries against `database/shopsphere.db`.
3. Export `reports/business_analysis_report.csv`, `reports/revenue_report.csv`, `reports/top_products.csv`, and `reports/top_customers.csv`.

## Owned Files & Exact Destination Paths
- `analysis/sql_queries.sql`
- `analysis/business_analysis.py`
- `reports/business_analysis_report.csv`
- `reports/revenue_report.csv`
- `reports/top_products.csv`
- `reports/top_customers.csv`
- `member_contributions/member4/README.md`

## Installation, Execution & Testing
Prerequisite: `database/shopsphere.db` populated by Member 1's `integration/integrate_data.py`.
```bash
pip install -r requirements.txt
python analysis/business_analysis.py
```
Verify all 4 CSV reports are generated in `reports/`.

## Integration Instructions (Git + Pull Request)
```bash
git clone https://github.com/zaid-as-w/ShopSphere-Day03.git
cd ShopSphere-Day03
git checkout main
git pull origin main
git checkout -b feature/business-analysis
# Copy all files from this ZIP into the cloned repository root (preserving folders)
git add .
git commit -m "feat: add 18 SQLite business analysis queries and reports"
git push -u origin feature/business-analysis
```
> **Note:** Pushing a branch does **not** automatically create a Pull Request. Open `https://github.com/zaid-as-w/ShopSphere-Day03`, click **Compare & pull request** (`base: main` <- `compare: feature/business-analysis`), submit the PR, and wait for Member 1 to review and merge.
