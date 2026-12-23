"""
Generates the Order Reconciliation CSV report from shopsphere.db.
Owner: Member 5 (Order Reconciliation and Management Dashboard)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from reconciliation.reconciliation_engine import run_reconciliation, summarize_reconciliation

DEFAULT_OUTPUT = PROJECT_ROOT / "reports" / "reconciliation_report.csv"


def generate_reconciliation_report(
    db_path: Optional[str | Path] = None,
    output_path: Optional[str | Path] = None,
) -> pd.DataFrame:
    """Run reconciliation engine and save reconciliation_report.csv."""
    df = run_reconciliation(db_path=db_path)
    out_file = Path(output_path) if output_path else DEFAULT_OUTPUT
    out_file.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_file, index=False)

    summary = summarize_reconciliation(df)
    print(f"[OK] Saved reconciliation report: {out_file} ({len(df)} issue(s))")
    for issue_type, cnt in sorted(summary.items()):
        print(f"     - {issue_type:<34}: {cnt}")
    return df


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate ShopSphere order reconciliation report.")
    parser.add_argument("--db-path", type=str, default=None)
    parser.add_argument("--output-path", type=str, default=None)
    args = parser.parse_args()
    generate_reconciliation_report(db_path=args.db_path, output_path=args.output_path)


if __name__ == "__main__":
    main()
