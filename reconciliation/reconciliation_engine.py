"""
Order Reconciliation Engine for ShopSphere (Stage 06).
Owner: Member 5 (Order Reconciliation and Management Dashboard)

Detects all six required reconciliation exceptions:
  1. Orders without payment records
  2. Payments without matching orders (orphan payments)
  3. Order/payment amount mismatches
  4. Cancelled orders with successful payments
  5. Paid orders with missing delivery records
  6. Deliveries marked DELIVERED when the order is CANCELLED
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Optional

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.db_connection import get_connection

RECON_COLUMNS = [
    "order_id",
    "issue_type",
    "expected_value",
    "actual_value",
    "issue_description",
    "reconciliation_status",
]


def run_reconciliation(db_path: Optional[str | Path] = None) -> pd.DataFrame:
    """Inspect shopsphere.db and return a DataFrame of all reconciliation issues."""
    issues: list[dict[str, Any]] = []
    conn = get_connection(db_path)
    try:
        # 1. Orders without payment records
        rows = conn.execute(
            """
            SELECT o.order_id, o.source_system, o.order_status, o.total_amount
            FROM Orders o
            LEFT JOIN Payments p ON o.order_id = p.order_id
            WHERE p.payment_id IS NULL
            ORDER BY o.order_id
            """
        ).fetchall()
        for r in rows:
            issues.append(
                {
                    "order_id": r["order_id"],
                    "issue_type": "MISSING_PAYMENT",
                    "expected_value": f"Payment record of INR {r['total_amount']:.2f}",
                    "actual_value": "NO_PAYMENT_RECORD",
                    "issue_description": (
                        f"{r['source_system']} order {r['order_id']} ({r['order_status']}) "
                        f"has no corresponding payment transaction."
                    ),
                    "reconciliation_status": "OPEN - ACTION REQUIRED",
                }
            )

        # 2. Payments without matching orders
        rows = conn.execute(
            """
            SELECT p.payment_id, p.order_reference, p.payment_amount, p.payment_status
            FROM Payments p
            LEFT JOIN Orders o ON p.order_id = o.order_id
            WHERE p.order_id IS NULL OR o.order_id IS NULL
            ORDER BY p.payment_id
            """
        ).fetchall()
        for r in rows:
            issues.append(
                {
                    "order_id": r["order_reference"] or r["payment_id"],
                    "issue_type": "ORPHAN_PAYMENT",
                    "expected_value": f"Matching order for ref {r['order_reference']}",
                    "actual_value": f"Payment {r['payment_id']} (INR {r['payment_amount']:.2f}, {r['payment_status']})",
                    "issue_description": (
                        f"Payment {r['payment_id']} references '{r['order_reference']}' "
                        f"which does not exist in unified Orders."
                    ),
                    "reconciliation_status": "OPEN - INVESTIGATE REF",
                }
            )

        # 3. Order / payment amount mismatches
        rows = conn.execute(
            """
            SELECT o.order_id, o.total_amount, p.payment_id, p.payment_amount, p.payment_status
            FROM Orders o
            JOIN Payments p ON o.order_id = p.order_id
            WHERE ABS(o.total_amount - p.payment_amount) > 0.01
            ORDER BY o.order_id
            """
        ).fetchall()
        for r in rows:
            diff = round(float(r["total_amount"]) - float(r["payment_amount"]), 2)
            issues.append(
                {
                    "order_id": r["order_id"],
                    "issue_type": "PAYMENT_AMOUNT_MISMATCH",
                    "expected_value": f"INR {r['total_amount']:.2f}",
                    "actual_value": f"INR {r['payment_amount']:.2f}",
                    "issue_description": (
                        f"Payment {r['payment_id']} ({r['payment_status']}) differs from order amount "
                        f"by INR {diff:.2f} (order={r['total_amount']:.2f}, paid={r['payment_amount']:.2f})."
                    ),
                    "reconciliation_status": "OPEN - AMOUNT DISCREPANCY",
                }
            )

        # 4. Cancelled orders with successful payments
        rows = conn.execute(
            """
            SELECT o.order_id, o.total_amount, p.payment_id, p.payment_amount, p.payment_status
            FROM Orders o
            JOIN Payments p ON o.order_id = p.order_id
            WHERE o.order_status = 'CANCELLED' AND p.payment_status = 'SUCCESS'
            ORDER BY o.order_id
            """
        ).fetchall()
        for r in rows:
            issues.append(
                {
                    "order_id": r["order_id"],
                    "issue_type": "CANCELLED_ORDER_PAID",
                    "expected_value": "REFUNDED or FAILED payment for cancelled order",
                    "actual_value": f"Payment {r['payment_id']} = SUCCESS (INR {r['payment_amount']:.2f})",
                    "issue_description": (
                        f"Order {r['order_id']} is CANCELLED but payment {r['payment_id']} "
                        f"remains SUCCESS without refund."
                    ),
                    "reconciliation_status": "OPEN - REFUND REQUIRED",
                }
            )

        # 5. Paid orders with missing delivery records
        rows = conn.execute(
            """
            SELECT o.order_id, o.order_status, p.payment_id, p.payment_amount
            FROM Orders o
            JOIN Payments p ON o.order_id = p.order_id
            LEFT JOIN Deliveries d ON o.order_id = d.order_id
            WHERE p.payment_status = 'SUCCESS'
              AND o.order_status != 'CANCELLED'
              AND d.delivery_id IS NULL
            ORDER BY o.order_id
            """
        ).fetchall()
        for r in rows:
            issues.append(
                {
                    "order_id": r["order_id"],
                    "issue_type": "MISSING_DELIVERY_FOR_PAID_ORDER",
                    "expected_value": "Active delivery record",
                    "actual_value": "NO_DELIVERY_RECORD",
                    "issue_description": (
                        f"Order {r['order_id']} ({r['order_status']}) has successful payment "
                        f"{r['payment_id']} (INR {r['payment_amount']:.2f}) but no delivery record."
                    ),
                    "reconciliation_status": "OPEN - DISPATCH REQUIRED",
                }
            )

        # 6. Deliveries marked DELIVERED when the order is CANCELLED
        rows = conn.execute(
            """
            SELECT o.order_id, o.order_status, d.delivery_id, d.delivery_status, d.courier_partner, d.delivery_date
            FROM Orders o
            JOIN Deliveries d ON o.order_id = d.order_id
            WHERE o.order_status = 'CANCELLED' AND d.delivery_status = 'DELIVERED'
            ORDER BY o.order_id
            """
        ).fetchall()
        for r in rows:
            issues.append(
                {
                    "order_id": r["order_id"],
                    "issue_type": "DELIVERED_BUT_CANCELLED",
                    "expected_value": "CANCELLED or RETURNED delivery status",
                    "actual_value": f"Delivery {r['delivery_id']} = DELIVERED ({r['courier_partner']})",
                    "issue_description": (
                        f"Order {r['order_id']} is CANCELLED but delivery {r['delivery_id']} "
                        f"was marked DELIVERED on {r['delivery_date'] or 'N/A'}."
                    ),
                    "reconciliation_status": "OPEN - STATUS CONFLICT",
                }
            )
    finally:
        conn.close()

    return pd.DataFrame(issues, columns=RECON_COLUMNS)


def summarize_reconciliation(df: pd.DataFrame) -> dict[str, int]:
    """Return issue counts grouped by issue_type."""
    if df.empty:
        return {}
    return df["issue_type"].value_counts().to_dict()


if __name__ == "__main__":
    from reconciliation.generate_reconciliation_report import generate_reconciliation_report

    generate_reconciliation_report()
