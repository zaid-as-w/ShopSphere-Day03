"""
Business Intelligence Analysis & Reporting module for ShopSphere (Stage 05).
Owner: Member 4 (Business Analysis and Reporting)
Executes all 18 SQLite-compatible business queries and exports CSV reports.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path
from typing import Optional

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.db_connection import get_connection

REPORTS_DIR = PROJECT_ROOT / "reports"

NAMED_QUERIES: dict[str, str] = {
    "01_total_website_orders": """
        SELECT 'WEBSITE' AS source_system, COUNT(*) AS total_orders,
               ROUND(COALESCE(SUM(total_amount), 0), 2) AS total_order_value
        FROM Orders WHERE source_system = 'WEBSITE';
    """,
    "02_total_mobile_orders": """
        SELECT 'MOBILE' AS source_system, COUNT(*) AS total_orders,
               ROUND(COALESCE(SUM(total_amount), 0), 2) AS total_order_value
        FROM Orders WHERE source_system = 'MOBILE';
    """,
    "03_total_sales": """
        SELECT COUNT(*) AS total_orders,
               ROUND(COALESCE(SUM(total_amount), 0), 2) AS gross_order_value,
               ROUND(COALESCE(SUM(CASE WHEN order_status != 'CANCELLED' THEN total_amount ELSE 0 END), 0), 2) AS total_sales
        FROM Orders;
    """,
    "04_sales_by_category": """
        SELECT p.category,
               COUNT(DISTINCT oi.order_id) AS order_count,
               SUM(oi.quantity) AS units_sold,
               ROUND(SUM(oi.line_total), 2) AS category_sales
        FROM Order_Items oi
        JOIN Products p ON oi.product_id = p.product_id
        JOIN Orders o ON oi.order_id = o.order_id
        WHERE o.order_status != 'CANCELLED'
        GROUP BY p.category
        ORDER BY category_sales DESC;
    """,
    "05_top_10_products": """
        SELECT p.product_id, p.product_name, p.category,
               SUM(oi.quantity) AS units_sold,
               ROUND(SUM(oi.line_total), 2) AS total_revenue
        FROM Order_Items oi
        JOIN Products p ON oi.product_id = p.product_id
        JOIN Orders o ON oi.order_id = o.order_id
        WHERE o.order_status != 'CANCELLED'
        GROUP BY p.product_id, p.product_name, p.category
        ORDER BY total_revenue DESC, units_sold DESC
        LIMIT 10;
    """,
    "06_top_10_customers": """
        SELECT c.customer_id, c.customer_name, c.city,
               COUNT(o.order_id) AS order_count,
               ROUND(SUM(o.total_amount), 2) AS total_purchase_value
        FROM Orders o
        JOIN Customers c ON o.customer_id = c.customer_id
        WHERE o.order_status != 'CANCELLED'
        GROUP BY c.customer_id, c.customer_name, c.city
        ORDER BY total_purchase_value DESC
        LIMIT 10;
    """,
    "07_daily_revenue": """
        SELECT o.order_date, COUNT(o.order_id) AS order_count,
               ROUND(SUM(o.total_amount), 2) AS daily_revenue
        FROM Orders o
        WHERE o.order_status != 'CANCELLED'
        GROUP BY o.order_date
        ORDER BY o.order_date ASC;
    """,
    "08_monthly_revenue": """
        SELECT substr(o.order_date, 1, 7) AS order_month,
               COUNT(o.order_id) AS order_count,
               ROUND(SUM(CASE WHEN o.source_system = 'WEBSITE' THEN o.total_amount ELSE 0 END), 2) AS website_revenue,
               ROUND(SUM(CASE WHEN o.source_system = 'MOBILE' THEN o.total_amount ELSE 0 END), 2) AS mobile_revenue,
               ROUND(SUM(o.total_amount), 2) AS monthly_revenue
        FROM Orders o
        WHERE o.order_status != 'CANCELLED'
        GROUP BY substr(o.order_date, 1, 7)
        ORDER BY order_month ASC;
    """,
    "09_payment_method_summary": """
        SELECT payment_method, COUNT(*) AS transaction_count,
               SUM(CASE WHEN payment_status = 'SUCCESS' THEN 1 ELSE 0 END) AS successful_count,
               SUM(CASE WHEN payment_status = 'FAILED' THEN 1 ELSE 0 END) AS failed_count,
               ROUND(SUM(CASE WHEN payment_status = 'SUCCESS' THEN payment_amount ELSE 0 END), 2) AS successful_amount
        FROM Payments
        GROUP BY payment_method
        ORDER BY successful_amount DESC;
    """,
    "10_failed_payments": """
        SELECT payment_id, order_reference, order_id, payment_date,
               payment_method, payment_amount, payment_status
        FROM Payments
        WHERE payment_status = 'FAILED'
        ORDER BY payment_date DESC;
    """,
    "11_cancelled_orders": """
        SELECT order_id, source_system, customer_id, order_date, total_amount, order_status
        FROM Orders
        WHERE order_status = 'CANCELLED'
        ORDER BY order_date DESC;
    """,
    "12_orders_pending_delivery": """
        SELECT o.order_id, o.source_system, o.order_date, o.order_status,
               COALESCE(d.delivery_status, 'NO_RECORD') AS delivery_status, o.total_amount
        FROM Orders o
        LEFT JOIN Deliveries d ON o.order_id = d.order_id
        WHERE o.order_status NOT IN ('CANCELLED', 'RETURNED')
          AND (d.delivery_id IS NULL OR d.delivery_status IN ('PENDING', 'DISPATCHED', 'IN_TRANSIT'))
        ORDER BY o.order_date ASC;
    """,
    "13_delivered_vs_returned": """
        SELECT order_status, COUNT(*) AS order_count,
               ROUND(SUM(total_amount), 2) AS total_amount
        FROM Orders
        WHERE order_status IN ('DELIVERED', 'RETURNED')
        GROUP BY order_status;
    """,
    "14_city_customer_summary": """
        SELECT COALESCE(city, 'Unknown') AS city, COUNT(*) AS customer_count
        FROM Customers
        GROUP BY COALESCE(city, 'Unknown')
        ORDER BY customer_count DESC, city ASC;
    """,
    "15_city_sales_summary": """
        SELECT COALESCE(c.city, 'Unknown') AS city,
               COUNT(DISTINCT o.order_id) AS order_count,
               ROUND(SUM(o.total_amount), 2) AS total_sales
        FROM Orders o
        LEFT JOIN Customers c ON o.customer_id = c.customer_id
        WHERE o.order_status != 'CANCELLED'
        GROUP BY COALESCE(c.city, 'Unknown')
        ORDER BY total_sales DESC;
    """,
    "16_low_stock_high_sales": """
        SELECT p.product_id, p.product_name, p.category, p.stock_quantity,
               SUM(oi.quantity) AS units_sold,
               ROUND(SUM(oi.line_total), 2) AS total_revenue
        FROM Products p
        JOIN Order_Items oi ON p.product_id = oi.product_id
        JOIN Orders o ON oi.order_id = o.order_id
        WHERE o.order_status != 'CANCELLED' AND p.stock_quantity <= 10
        GROUP BY p.product_id, p.product_name, p.category, p.stock_quantity
        HAVING SUM(oi.quantity) >= 2
        ORDER BY p.stock_quantity ASC, units_sold DESC;
    """,
    "17_repeat_customers": """
        SELECT c.customer_id, c.customer_name, c.city,
               COUNT(o.order_id) AS order_count,
               COUNT(DISTINCT o.source_system) AS channels_used,
               ROUND(SUM(o.total_amount), 2) AS total_spent
        FROM Customers c
        JOIN Orders o ON c.customer_id = o.customer_id
        GROUP BY c.customer_id, c.customer_name, c.city
        HAVING COUNT(o.order_id) >= 2
        ORDER BY order_count DESC, total_spent DESC;
    """,
    "18_payment_amount_mismatches": """
        SELECT o.order_id, o.source_system, o.order_date,
               ROUND(o.total_amount, 2) AS calculated_order_amount,
               ROUND(p.payment_amount, 2) AS payment_amount,
               ROUND(o.total_amount - p.payment_amount, 2) AS difference,
               p.payment_status
        FROM Orders o
        JOIN Payments p ON o.order_id = p.order_id
        WHERE ABS(o.total_amount - p.payment_amount) > 0.01
        ORDER BY ABS(o.total_amount - p.payment_amount) DESC;
    """,
}


def execute_all_queries(db_path: Optional[str | Path] = None) -> dict[str, pd.DataFrame]:
    """Execute all 18 business analysis queries against shopsphere.db."""
    conn = get_connection(db_path)
    results: dict[str, pd.DataFrame] = {}
    try:
        for key, sql in NAMED_QUERIES.items():
            results[key] = pd.read_sql_query(sql, conn)
    finally:
        conn.close()
    return results


def run_all_reports(
    db_path: Optional[str | Path] = None,
    reports_dir: Optional[str | Path] = None,
) -> dict[str, pd.DataFrame]:
    """Run all 18 queries and export required CSV deliverables."""
    out_dir = Path(reports_dir) if reports_dir else REPORTS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    results = execute_all_queries(db_path)

    # Specific deliverable CSVs
    results["08_monthly_revenue"].to_csv(out_dir / "revenue_report.csv", index=False)
    results["05_top_10_products"].to_csv(out_dir / "top_products.csv", index=False)
    results["06_top_10_customers"].to_csv(out_dir / "top_customers.csv", index=False)

    # Consolidated business analysis summary CSV (key-value summary across all 18 queries)
    summary_path = out_dir / "business_analysis_report.csv"
    with summary_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["report_section", "row_number", "record_summary"])
        for section, df in results.items():
            if df.empty:
                writer.writerow([section, 0, "No matching records"])
                continue
            for idx, row in df.iterrows():
                desc = " | ".join(f"{col}={row[col]}" for col in df.columns)
                writer.writerow([section, idx + 1, desc])

    print(f"[OK] Saved business reports to: {out_dir}")
    print(f"     - {summary_path.name} (all 18 queries)")
    print(f"     - revenue_report.csv ({len(results['08_monthly_revenue'])} months)")
    print(f"     - top_products.csv ({len(results['05_top_10_products'])} rows)")
    print(f"     - top_customers.csv ({len(results['06_top_10_customers'])} rows)")
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Run ShopSphere business analysis SQL reports.")
    parser.add_argument("--db-path", type=str, default=None)
    parser.add_argument("--reports-dir", type=str, default=None)
    args = parser.parse_args()
    run_all_reports(db_path=args.db_path, reports_dir=args.reports_dir)


if __name__ == "__main__":
    main()
