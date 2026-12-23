# Member 3 — Data Mapping, Cleaning & Transformation

- **Role:** Data Mapping & Cleaning Engineer
- **GitHub Branch:** `feature/data-cleaning-mapping`
- **Repository:** `https://github.com/zaid-as-w/ShopSphere-Day03`

## Responsibilities
1. Map `website_order_id` and `mobile_order_id` to unified `order_id` (`ORD-WEB-*`, `ORD-MOB-*`).
2. Map `product_id` and `item_code` (`ITEM501` -> `PROD101`) via `mapping/product_mapping.csv`.
3. Match customers across platforms by ID, standardized 10-digit mobile, or email (never name alone).
4. Standardize dates (`YYYY-MM-DD`), mobile numbers, order/payment/delivery statuses, and numeric fields.
5. Remove duplicates, flag missing/invalid references, fix negative prices, validate payments vs calculated order amounts.
6. Generate `data/processed/unified_orders.csv` (retaining `source_system`) and `reports/data_quality_report.csv`.

## Owned Files & Exact Destination Paths
- `mapping/data_mapping.py`
- `mapping/product_mapping.csv`
- `mapping/customer_mapping.py`
- `cleaning/clean_data.py`
- `cleaning/transform_data.py`
- `data/processed/unified_orders.csv`
- `data/processed/customers_clean.csv`
- `data/processed/products_clean.csv`
- `data/processed/payments_clean.csv`
- `data/processed/deliveries_clean.csv`
- `reports/data_quality_report.csv`
- `member_contributions/member3/README.md`

## Installation, Execution & Testing
```bash
pip install -r requirements.txt
python cleaning/clean_data.py
python cleaning/transform_data.py
python -m unittest tests/test_acceptance.py -k "customer_matching or product_mapping"
```

## Integration Instructions (Git + Pull Request)
```bash
git clone https://github.com/zaid-as-w/ShopSphere-Day03.git
cd ShopSphere-Day03
git checkout main
git pull origin main
git checkout -b feature/data-cleaning-mapping
# Copy all files from this ZIP into the cloned repository root (preserving folders)
git add .
git commit -m "feat: add data mapping, cleaning and unified orders pipeline"
git push -u origin feature/data-cleaning-mapping
```
> **Note:** Pushing a branch does **not** automatically create a Pull Request. Open `https://github.com/zaid-as-w/ShopSphere-Day03`, click **Compare & pull request** (`base: main` <- `compare: feature/data-cleaning-mapping`), submit the PR, and wait for Member 1 to review and merge.
