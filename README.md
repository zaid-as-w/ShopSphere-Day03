# Member 2 — Source Data Discovery & Data Profiling

- **Role:** Data Discovery & Profiling Engineer
- **GitHub Branch:** `feature/data-profiling`
- **Repository:** `https://github.com/zaid-as-w/ShopSphere-Day03`

## Responsibilities
1. Provide 6 realistic synthetic CSV datasets in `data/source/` with intentional data quality complications.
2. Load and profile all six datasets (record counts, columns, data types, missing values, duplicates).
3. Compare Website vs Mobile order schemas and identify common business keys.
4. Generate `reports/source_data_profiling.csv` and `reports/source_data_profiling.txt`.

## Owned Files & Exact Destination Paths
- `data/source/website_orders.csv`
- `data/source/mobile_orders.csv`
- `data/source/customers.csv`
- `data/source/products.csv`
- `data/source/payments.csv`
- `data/source/deliveries.csv`
- `profiling/profile_data.py`
- `profiling/generate_profile_report.py`
- `reports/source_data_profiling.csv`
- `reports/source_data_profiling.txt`
- `member_contributions/member2/README.md`

## Installation, Execution & Testing
```bash
pip install -r requirements.txt
python profiling/profile_data.py
# Or explicitly:
python profiling/generate_profile_report.py
```
Verify outputs exist at `reports/source_data_profiling.csv` and `reports/source_data_profiling.txt` (6 datasets, 274 raw records).

## Integration Instructions (Git + Pull Request)
```bash
git clone https://github.com/zaid-as-w/ShopSphere-Day03.git
cd ShopSphere-Day03
git checkout main
git pull origin main
git checkout -b feature/data-profiling
# Copy all files from this ZIP into the cloned repository root (preserving folders)
git add .
git commit -m "feat: add source datasets and data profiling module"
git push -u origin feature/data-profiling
```
> **Note:** Pushing a branch does **not** automatically create a Pull Request. Open `https://github.com/zaid-as-w/ShopSphere-Day03`, click **Compare & pull request** (`base: main` <- `compare: feature/data-profiling`), submit the PR, and wait for Member 1 to review and merge.
