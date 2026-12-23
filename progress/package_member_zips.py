"""
Creates the four isolated member contribution ZIP packages inside dist/:
  - ShopSphere_Member2.zip
  - ShopSphere_Member3.zip
  - ShopSphere_Member4.zip
  - ShopSphere_Member5.zip
Each ZIP includes only that member's assigned files plus their README.md.
"""

from __future__ import annotations

import zipfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DIST_DIR = PROJECT_ROOT / "dist"

MEMBER_PACKAGES: dict[str, list[str]] = {
    "ShopSphere_Member2.zip": [
        "data/source/website_orders.csv",
        "data/source/mobile_orders.csv",
        "data/source/customers.csv",
        "data/source/products.csv",
        "data/source/payments.csv",
        "data/source/deliveries.csv",
        "profiling/profile_data.py",
        "profiling/generate_profile_report.py",
        "reports/source_data_profiling.csv",
        "reports/source_data_profiling.txt",
        "member_contributions/member2/README.md",
    ],
    "ShopSphere_Member3.zip": [
        "mapping/data_mapping.py",
        "mapping/product_mapping.csv",
        "mapping/customer_mapping.py",
        "cleaning/clean_data.py",
        "cleaning/transform_data.py",
        "data/processed/unified_orders.csv",
        "data/processed/customers_clean.csv",
        "data/processed/products_clean.csv",
        "data/processed/payments_clean.csv",
        "data/processed/deliveries_clean.csv",
        "reports/data_quality_report.csv",
        "member_contributions/member3/README.md",
    ],
    "ShopSphere_Member4.zip": [
        "analysis/sql_queries.sql",
        "analysis/business_analysis.py",
        "reports/business_analysis_report.csv",
        "reports/revenue_report.csv",
        "reports/top_products.csv",
        "reports/top_customers.csv",
        "member_contributions/member4/README.md",
    ],
    "ShopSphere_Member5.zip": [
        "reconciliation/reconciliation_engine.py",
        "reconciliation/generate_reconciliation_report.py",
        "dashboard/app.py",
        "dashboard/charts.py",
        "dashboard/generate_screenshots.py",
        "reports/reconciliation_report.csv",
        "reports/dashboard_screenshots/01_source_data_profiling.png",
        "reports/dashboard_screenshots/02_cleaning_and_unified_orders.png",
        "reports/dashboard_screenshots/03_sqlite_database_tables.png",
        "reports/dashboard_screenshots/04_business_analysis_results.png",
        "reports/dashboard_screenshots/05_reconciliation_issues.png",
        "reports/dashboard_screenshots/06_management_dashboard_overview.png",
        "reports/dashboard_screenshots/07_acceptance_test_results.png",
        "member_contributions/member5/README.md",
    ],
}


def build_zips() -> None:
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    for zip_name, rel_paths in MEMBER_PACKAGES.items():
        zip_path = DIST_DIR / zip_name
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            # Also include a top-level README.md copy for immediate visibility on unzip
            member_readme = next(p for p in rel_paths if p.endswith("README.md"))
            zf.write(PROJECT_ROOT / member_readme, arcname="README.md")
            for rel in rel_paths:
                full = PROJECT_ROOT / rel
                if not full.exists():
                    raise FileNotFoundError(f"Missing expected file for {zip_name}: {full}")
                zf.write(full, arcname=rel)
        size_kb = zip_path.stat().st_size / 1024
        print(f"[OK] Created {zip_path.name} ({len(rel_paths)} files, {size_kb:.1f} KB)")


if __name__ == "__main__":
    build_zips()
