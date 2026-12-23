"""
Master end-to-end pipeline runner for ShopSphere.
Executes all stages sequentially:
  1. Database Initialization (shopsphere.db)
  2. Stage 01: Source Data Profiling
  3. Stage 02-03: Data Mapping, Cleaning & Unified Orders Generation
  4. Stage 04: Incremental Data Integration & DB Validation
  5. Stage 05: Business Intelligence Analysis & SQL Reports
  6. Stage 06: Order Reconciliation Engine
  7. Acceptance Test Suite (All 7 Tests)
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def run_pipeline() -> None:
    print("\n" + "=" * 76)
    print("SHOPSPHERE - UNIFIED E-COMMERCE DATA INTEGRATION PIPELINE")
    print("=" * 76)

    print("\n[1/7] Initializing SQLite database...")
    from database.init_db import init_database

    db_file = init_database()
    print(f"      Database ready: {db_file}")

    print("\n[2/7] Running Stage 01 - Source Data Discovery & Profiling...")
    from profiling.generate_profile_report import generate_profile_reports

    generate_profile_reports()

    print("\n[3/7] Running Stage 02-03 - Data Mapping, Cleaning & Transformation...")
    from cleaning.clean_data import clean_all_datasets

    clean_all_datasets(save_outputs=True)

    print("\n[4/7] Running Stage 04 - Incremental Data Integration & Validation...")
    from integration.integrate_data import integrate_from_processed
    from integration.validation import validate_database

    res = integrate_from_processed(db_path=db_file)
    st = res["stats"]
    print(f"      ETL stats -> Seen={st['seen']} Inserted={st['inserted']} Updated={st['updated']} Skipped={st['skipped']}")
    val = validate_database(db_path=db_file)
    print(f"      DB Validation: {'PASSED' if val['all_passed'] else 'FAILED'}")

    print("\n[5/7] Running Stage 05 - Business Intelligence Analysis...")
    from analysis.business_analysis import run_all_reports

    run_all_reports(db_path=db_file)

    print("\n[6/7] Running Stage 06 - Order Reconciliation Engine...")
    from reconciliation.generate_reconciliation_report import generate_reconciliation_report

    generate_reconciliation_report(db_path=db_file)

    print("\n[7/7] Running Acceptance Tests (Tests 1-7)...")
    test_proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
        cwd=str(PROJECT_ROOT),
        check=False,
    )
    if test_proc.returncode != 0:
        raise SystemExit("Acceptance test suite failed!")

    print("\n" + "=" * 76)
    print("PIPELINE COMPLETED SUCCESSFULLY!")
    print("Launch dashboard with: streamlit run dashboard/app.py")
    print("=" * 76 + "\n")


if __name__ == "__main__":
    run_pipeline()
