"""
Generates CSV and plain-text source data profiling reports for ShopSphere.
Owner: Member 2 (Source Data Discovery and Data Profiling)
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from profiling.profile_data import profile_all_datasets

REPORTS_DIR = PROJECT_ROOT / "reports"
CSV_REPORT_PATH = REPORTS_DIR / "source_data_profiling.csv"
TXT_REPORT_PATH = REPORTS_DIR / "source_data_profiling.txt"


def generate_profile_reports(
    source_dir: Path | str | None = None,
    csv_path: Path | None = None,
    txt_path: Path | None = None,
) -> tuple[Path, Path]:
    """Run profiling and write CSV and TXT profiling deliverables."""
    result = profile_all_datasets(source_dir)
    out_csv = csv_path or CSV_REPORT_PATH
    out_txt = txt_path or TXT_REPORT_PATH
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    out_txt.parent.mkdir(parents=True, exist_ok=True)

    # Write flat column-level CSV report
    fieldnames = [
        "dataset",
        "column",
        "dtype_inferred",
        "row_count",
        "missing_count",
        "missing_pct",
        "unique_non_null",
        "exact_duplicate_rows",
        "key_duplicate_rows",
        "business_key",
    ]
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for prof in result["profiles"].values():
            for row in prof["column_profiles"]:
                writer.writerow(row)

    # Write human-readable TXT profiling report
    lines: list[str] = []
    lines.append("=" * 78)
    lines.append("SHOPSPHERE - SOURCE DATA PROFILING REPORT (STAGE 01)")
    lines.append("=" * 78)
    lines.append("")

    total_rows = sum(p["rows"] for p in result["profiles"].values())
    lines.append(f"Total Source Datasets : {len(result['profiles'])}")
    lines.append(f"Total Raw Records     : {total_rows}")
    lines.append("")

    lines.append("1. DATASET OVERVIEW")
    lines.append("-" * 78)
    lines.append(f"{'Dataset':<18} {'Rows':>6} {'Cols':>6} {'Missing':>9} {'Dupes':>7}  {'Business Key'}")
    lines.append("-" * 78)
    for name, p in result["profiles"].items():
        lines.append(
            f"{name:<18} {p['rows']:>6} {len(p['columns']):>6} "
            f"{p['total_missing_cells']:>9} {p['exact_duplicates']:>7}  {p['business_key']}"
        )
    lines.append("")

    lines.append("2. DETECTED DATA ANOMALIES BY DATASET")
    lines.append("-" * 78)
    for name, p in result["profiles"].items():
        lines.append(f"[{name}]")
        if p["anomalies"]:
            for anomaly in p["anomalies"]:
                lines.append(f"  - {anomaly}")
        else:
            lines.append("  - No structural anomalies detected.")
        lines.append("")

    lines.append("3. WEBSITE vs MOBILE ORDER STRUCTURE COMPARISON")
    lines.append("-" * 78)
    lines.append(f"{'Concept':<20} {'Website Col':<20} {'Mobile Col':<20} Integration Rule")
    lines.append("-" * 78)
    for row in result["order_structure_comparison"]:
        lines.append(
            f"{row['concept']:<20} {row['website_orders_col']:<20} "
            f"{row['mobile_orders_col']:<20} {row['integration_rule']}"
        )
    lines.append("")

    checks = result["cross_dataset_checks"]
    lines.append("4. CROSS-DATASET REFERENCE CHECKS")
    lines.append("-" * 78)
    lines.append(f"Missing Website customer_id refs : {checks['missing_web_customer_refs']}")
    lines.append(f"Unknown Website customer_id refs : {checks['unknown_web_customer_refs']}")
    lines.append(f"Unknown Website product_id refs  : {checks['unknown_web_product_refs']}")
    lines.append(
        f"Orphan Payment order references  : {', '.join(checks['orphan_payment_order_refs']) or 'None'}"
    )
    lines.append(
        f"Orphan Delivery order references : {', '.join(checks['orphan_delivery_order_refs']) or 'None'}"
    )
    lines.append(
        f"Orders without payment records   : {', '.join(checks['orders_without_payment']) or 'None'}"
    )
    lines.append(
        f"Orders without delivery records  : {', '.join(checks['orders_without_delivery']) or 'None'}"
    )
    lines.append("")
    lines.append("=" * 78)

    out_txt.write_text("\n".join(lines), encoding="utf-8")
    print(f"[OK] Profiling CSV saved : {out_csv}")
    print(f"[OK] Profiling TXT saved : {out_txt}")
    return out_csv, out_txt


if __name__ == "__main__":
    generate_profile_reports()
