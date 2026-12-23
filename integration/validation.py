"""
Central SQLite database validation checks for ShopSphere.
Owner: Member 1 (Project Architecture, Database & Integration)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, Optional

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.db_connection import get_connection, get_table_counts


def validate_database(db_path: Optional[str | Path] = None) -> dict[str, Any]:
    """Validate schema integrity, foreign keys, duplicates, and key business metrics."""
    conn = get_connection(db_path)
    checks: list[dict[str, Any]] = []
    try:
        counts = get_table_counts(conn)

        # 1. PRAGMA foreign_key_check
        fk_violations = conn.execute("PRAGMA foreign_key_check;").fetchall()
        checks.append(
            {
                "check": "Foreign key integrity (PRAGMA foreign_key_check)",
                "passed": len(fk_violations) == 0,
                "detail": f"{len(fk_violations)} violation(s)",
            }
        )

        # 2. Core tables non-empty
        for tbl in ("Customers", "Products", "Product_Mapping", "Orders", "Order_Items", "Payments", "Deliveries"):
            ok = counts.get(tbl, 0) > 0
            checks.append(
                {
                    "check": f"Table '{tbl}' populated",
                    "passed": ok,
                    "detail": f"{counts.get(tbl, 0)} rows",
                }
            )

        # 3. Duplicate source orders check
        dup_orders = conn.execute(
            """
            SELECT source_system, source_order_id, COUNT(*) AS cnt
            FROM Orders
            GROUP BY source_system, source_order_id
            HAVING cnt > 1
            """
        ).fetchall()
        checks.append(
            {
                "check": "No duplicate (source_system, source_order_id) in Orders",
                "passed": len(dup_orders) == 0,
                "detail": f"{len(dup_orders)} duplicate group(s)",
            }
        )

        # 4. Indexes exist
        idx_rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'idx_%';"
        ).fetchall()
        checks.append(
            {
                "check": "Performance indexes created",
                "passed": len(idx_rows) >= 10,
                "detail": f"{len(idx_rows)} index(es) present",
            }
        )

        # 5. ETL metadata recorded
        etl_rows = conn.execute("SELECT job_name, last_successful_load, status FROM ETL_Metadata").fetchall()
        checks.append(
            {
                "check": "Incremental ETL metadata recorded",
                "passed": len(etl_rows) > 0,
                "detail": f"{len(etl_rows)} job(s) tracked",
            }
        )

        # 6. Product mapping check (ITEM501 -> PROD101)
        pmap = conn.execute(
            "SELECT product_id FROM Product_Mapping WHERE source_code = 'ITEM501'"
        ).fetchone()
        checks.append(
            {
                "check": "Product mapping ITEM501 -> PROD101",
                "passed": pmap is not None and pmap["product_id"] == "PROD101",
                "detail": pmap["product_id"] if pmap else "MISSING",
            }
        )

        all_passed = all(c["passed"] for c in checks)
    finally:
        conn.close()

    return {"all_passed": all_passed, "checks": checks, "table_counts": counts}


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate ShopSphere SQLite database.")
    parser.add_argument("--db-path", type=str, default=None)
    args = parser.parse_args()

    result = validate_database(db_path=args.db_path)
    print("=" * 72)
    print("SHOPSPHERE DATABASE VALIDATION SUMMARY")
    print("=" * 72)
    for c in result["checks"]:
        status = "PASS" if c["passed"] else "FAIL"
        print(f"[{status}] {c['check']:<52} | {c['detail']}")
    print("=" * 72)
    print("OVERALL:", "PASSED" if result["all_passed"] else "FAILED")
    if not result["all_passed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
