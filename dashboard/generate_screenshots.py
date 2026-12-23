"""
Generates genuine, data-driven visual output screenshots in reports/dashboard_screenshots/
rendered directly from shopsphere.db, source CSVs, reconciliation engine, and test reports.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dashboard.charts import (
    chart_category_performance,
    chart_channel_sales,
    chart_city_sales,
    chart_monthly_revenue,
    chart_reconciliation_issues,
    chart_status_breakdown,
    chart_top_products,
)
from database.db_connection import get_connection, get_table_counts
from reconciliation.reconciliation_engine import run_reconciliation

SHOTS_DIR = PROJECT_ROOT / "reports" / "dashboard_screenshots"


def _render_text_card(title: str, body: str, output_path: Path, figsize=(11.5, 6.8), font_size=8.6) -> None:
    fig = plt.figure(figsize=figsize, dpi=140, facecolor="#0F172A")
    ax = fig.add_axes([0.02, 0.03, 0.96, 0.87], facecolor="#1E293B")
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_color("#334155")
    fig.text(0.03, 0.935, title, color="#F8FAFC", fontsize=13.5, fontweight="bold", va="center")
    ax.text(
        0.02, 0.96, body,
        color="#E2E8F0", fontsize=font_size, family="monospace",
        va="top", ha="left", transform=ax.transAxes, linespacing=1.35,
    )
    fig.savefig(output_path, facecolor=fig.get_facecolor())
    plt.close(fig)


def generate_all_screenshots() -> list[Path]:
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)
    generated: list[Path] = []

    # 1. Source data records & profiling
    prof_txt = (PROJECT_ROOT / "reports" / "source_data_profiling.txt").read_text(encoding="utf-8")
    p1 = SHOTS_DIR / "01_source_data_profiling.png"
    _render_text_card("ShopSphere — Stage 01: Source Data Discovery & Profiling", "\n".join(prof_txt.splitlines()[:44]), p1, figsize=(11.5, 7.2), font_size=8.0)
    generated.append(p1)

    # 2. Sample unified orders & cleaning summary
    dq = pd.read_csv(PROJECT_ROOT / "reports" / "data_quality_report.csv")
    uo = pd.read_csv(PROJECT_ROOT / "data" / "processed" / "unified_orders.csv").head(8)
    body2 = (
        "DATA QUALITY SUMMARY (reports/data_quality_report.csv)\n"
        + "-" * 98 + "\n"
        + dq.to_string(index=False)
        + "\n\nSAMPLE UNIFIED ORDERS (data/processed/unified_orders.csv - first 8 rows)\n"
        + "-" * 98 + "\n"
        + uo[["order_id", "source_system", "customer_id", "product_id", "order_date", "total_amount", "order_status", "data_quality_flag"]].to_string(index=False)
    )
    p2 = SHOTS_DIR / "02_cleaning_and_unified_orders.png"
    _render_text_card("ShopSphere — Stage 02–03: Data Cleaning & Unified Orders Dataset", body2, p2, figsize=(12.8, 7.6), font_size=7.4)
    generated.append(p2)

    # 3. SQLite database tables & incremental metadata
    conn = get_connection()
    try:
        counts = get_table_counts(conn)
        meta = pd.read_sql_query("SELECT job_name, last_successful_load, records_processed, records_inserted, records_updated, records_skipped, status FROM ETL_Metadata", conn)
        logs = pd.read_sql_query("SELECT log_id, run_timestamp, records_seen, records_inserted, records_updated, records_skipped FROM ETL_Load_Log ORDER BY log_id", conn)
        orders_df = pd.read_sql_query(
            """
            SELECT o.order_id, o.source_system, o.order_date, o.order_status, o.total_amount,
                   COALESCE(c.city, 'Unknown') AS city,
                   COALESCE(p.product_name, 'Unmapped') AS product_name,
                   COALESCE(p.category, 'Unknown') AS category,
                   COALESCE(pay.payment_status, 'NO_RECORD') AS payment_status,
                   COALESCE(d.delivery_status, 'NO_RECORD') AS delivery_status
            FROM Orders o
            LEFT JOIN Customers c ON o.customer_id = c.customer_id
            LEFT JOIN Order_Items oi ON o.order_id = oi.order_id
            LEFT JOIN Products p ON oi.product_id = p.product_id
            LEFT JOIN Payments pay ON o.order_id = pay.order_id
            LEFT JOIN Deliveries d ON o.order_id = d.order_id
            """,
            conn,
        )
        cust_cnt = counts["Customers"]
        prod_cnt = counts["Products"]
    finally:
        conn.close()

    count_lines = "\n".join(f"  {tbl:<26} : {cnt:>4} rows" for tbl, cnt in counts.items())
    body3 = (
        "SQLITE CENTRAL DATABASE (database/shopsphere.db)\n"
        + "-" * 86 + "\n"
        + count_lines
        + "\n\nETL METADATA (Latest Run)\n"
        + "-" * 86 + "\n"
        + meta.to_string(index=False)
        + "\n\nETL LOAD LOG (Proving Idempotent Incremental Loading)\n"
        + "-" * 86 + "\n"
        + logs.to_string(index=False)
    )
    p3 = SHOTS_DIR / "03_sqlite_database_tables.png"
    _render_text_card("ShopSphere — Stage 04: Central SQLite Database & ETL Audit Log", body3, p3, figsize=(11.8, 6.8), font_size=8.2)
    generated.append(p3)

    # 4. Business analysis visual overview
    non_cancelled = orders_df[orders_df["order_status"] != "CANCELLED"]
    fig, axes = plt.subplots(2, 2, figsize=(12.4, 8.2), dpi=135, facecolor="#F8FAFC")
    fig.suptitle("ShopSphere — Stage 05: Business Intelligence Analysis Summary", fontsize=14, fontweight="bold", color="#0F172A", y=0.97)

    # Channel Sales
    ch = non_cancelled.groupby("source_system")["total_amount"].sum().reindex(["WEBSITE", "MOBILE"]).fillna(0)
    b = axes[0, 0].bar(ch.index, ch.values, color=["#2563EB", "#0D9488"], width=0.5)
    for bar, val in zip(b, ch.values):
        axes[0, 0].text(bar.get_x() + bar.get_width() / 2, val, f"₹{val:,.0f}", ha="center", va="bottom", fontsize=9, fontweight="bold")
    axes[0, 0].set_title("Website vs Mobile Sales (INR)", fontweight="bold")
    axes[0, 0].grid(axis="y", linestyle="--", alpha=0.35)

    # Monthly Revenue
    tmp = non_cancelled.copy()
    tmp["month"] = tmp["order_date"].astype(str).str.slice(0, 7)
    m = tmp.groupby("month")["total_amount"].sum().sort_index()
    axes[0, 1].plot(m.index, m.values, marker="o", linewidth=2.4, color="#2563EB")
    axes[0, 1].set_title("Monthly Revenue Trend (INR)", fontweight="bold")
    axes[0, 1].tick_params(axis="x", rotation=25)
    axes[0, 1].grid(axis="y", linestyle="--", alpha=0.35)

    # Top Products
    tp = non_cancelled[non_cancelled["product_name"] != "Unmapped"].groupby("product_name")["total_amount"].sum().sort_values(ascending=True).tail(8)
    axes[1, 0].barh(tp.index, tp.values, color="#0D9488")
    axes[1, 0].set_title("Top 8 Selling Products (INR)", fontweight="bold")
    axes[1, 0].grid(axis="x", linestyle="--", alpha=0.35)

    # Category Sales
    cat = non_cancelled[non_cancelled["category"] != "Unknown"].groupby("category")["total_amount"].sum().sort_values(ascending=False)
    axes[1, 1].bar(cat.index, cat.values, color=["#2563EB", "#0D9488", "#F59E0B", "#7C3AED", "#EC4899", "#10B981"][: len(cat)])
    axes[1, 1].set_title("Sales by Product Category (INR)", fontweight="bold")
    axes[1, 1].tick_params(axis="x", rotation=20)
    axes[1, 1].grid(axis="y", linestyle="--", alpha=0.35)

    for ax in axes.flat:
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    fig.tight_layout(rect=[0, 0, 1, 0.94])
    p4 = SHOTS_DIR / "04_business_analysis_results.png"
    fig.savefig(p4, facecolor=fig.get_facecolor())
    plt.close(fig)
    generated.append(p4)

    # 5. Reconciliation issues screenshot
    recon_df = run_reconciliation()
    fig = plt.figure(figsize=(12.6, 7.2), dpi=135, facecolor="#F8FAFC")
    fig.suptitle(f"ShopSphere — Stage 06: Order Reconciliation Report ({len(recon_df)} Exceptions)", fontsize=14, fontweight="bold", color="#0F172A", y=0.96)
    ax1 = fig.add_axes([0.07, 0.50, 0.48, 0.38])
    rc = recon_df["issue_type"].value_counts().sort_values(ascending=True)
    bars = ax1.barh(rc.index, rc.values, color="#DC2626")
    for bar, val in zip(bars, rc.values):
        ax1.text(val + 0.05, bar.get_y() + bar.get_height() / 2, str(int(val)), va="center", fontweight="bold")
    ax1.set_title("Exceptions by Category", fontweight="bold")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    ax2 = fig.add_axes([0.03, 0.04, 0.94, 0.40], facecolor="#0F172A")
    ax2.set_xticks([])
    ax2.set_yticks([])
    sample_r = recon_df[["order_id", "issue_type", "expected_value", "actual_value", "reconciliation_status"]].head(12).to_string(index=False)
    ax2.text(0.01, 0.94, "SAMPLE RECONCILIATION RECORDS (reports/reconciliation_report.csv)\n" + sample_r, color="#E2E8F0", fontsize=7.0, family="monospace", va="top", transform=ax2.transAxes)
    p5 = SHOTS_DIR / "05_reconciliation_issues.png"
    fig.savefig(p5, facecolor=fig.get_facecolor())
    plt.close(fig)
    generated.append(p5)

    # 6. Dashboard composite overview (matching Streamlit layout)
    fig = plt.figure(figsize=(13.2, 8.6), dpi=135, facecolor="#F8FAFC")
    fig.suptitle("ShopSphere — Stage 07: Management Dashboard Overview (Streamlit / Matplotlib)", fontsize=14.5, fontweight="bold", color="#0F172A", y=0.97)
    kpis = [
        ("TOTAL ORDERS", f"{orders_df['order_id'].nunique()}"),
        ("TOTAL REVENUE", f"₹{non_cancelled['total_amount'].sum():,.0f}"),
        ("CUSTOMERS", f"{cust_cnt}"),
        ("PRODUCTS", f"{prod_cnt}"),
        ("RECON ISSUES", f"{len(recon_df)}"),
    ]
    for i, (label, val) in enumerate(kpis):
        x = 0.04 + i * 0.188
        axk = fig.add_axes([x, 0.80, 0.17, 0.11], facecolor="#FFFFFF")
        axk.set_xticks([])
        axk.set_yticks([])
        for sp in axk.spines.values():
            sp.set_color("#CBD5E1")
            sp.set_linewidth(1.2)
        axk.text(0.5, 0.68, label, ha="center", va="center", fontsize=8.0, fontweight="bold", color="#64748B", transform=axk.transAxes)
        axk.text(0.5, 0.30, val, ha="center", va="center", fontsize=16, fontweight="bold", color="#1E3A8A" if i < 4 else "#DC2626", transform=axk.transAxes)

    # Bottom charts
    ax_p = fig.add_axes([0.04, 0.42, 0.29, 0.32])
    pc = orders_df["payment_status"].value_counts()
    ax_p.pie(pc.values, labels=pc.index, autopct="%1.0f%%", startangle=140, colors=["#0D9488", "#DC2626", "#F59E0B", "#64748B", "#7C3AED"][: len(pc)], textprops={"fontsize": 7.5})
    ax_p.set_title("Payment Status Summary", fontweight="bold", fontsize=10)

    ax_d = fig.add_axes([0.36, 0.42, 0.29, 0.32])
    dc = orders_df["delivery_status"].value_counts()
    ax_d.pie(dc.values, labels=dc.index, autopct="%1.0f%%", startangle=140, colors=["#2563EB", "#F59E0B", "#0D9488", "#DC2626", "#7C3AED", "#64748B"][: len(dc)], textprops={"fontsize": 7.0})
    ax_d.set_title("Delivery Status Summary", fontweight="bold", fontsize=10)

    ax_c = fig.add_axes([0.69, 0.44, 0.28, 0.29])
    city_s = non_cancelled.groupby("city")["total_amount"].sum().sort_values(ascending=False).head(6)
    ax_c.bar(city_s.index, city_s.values, color="#2563EB")
    ax_c.set_title("Top Cities by Sales", fontweight="bold", fontsize=10)
    ax_c.tick_params(axis="x", rotation=25, labelsize=7.5)
    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)

    ax_t = fig.add_axes([0.05, 0.08, 0.91, 0.26])
    tmp = non_cancelled.copy()
    tmp["month"] = tmp["order_date"].astype(str).str.slice(0, 7)
    piv = tmp.pivot_table(index="month", columns="source_system", values="total_amount", aggfunc="sum", fill_value=0).sort_index()
    ax_t.plot(piv.index, piv.sum(axis=1), marker="o", linewidth=2.5, color="#1E3A8A", label="Total")
    if "WEBSITE" in piv.columns:
        ax_t.plot(piv.index, piv["WEBSITE"], marker="s", linestyle="--", color="#2563EB", label="Website")
    if "MOBILE" in piv.columns:
        ax_t.plot(piv.index, piv["MOBILE"], marker="^", linestyle="--", color="#0D9488", label="Mobile")
    ax_t.legend(frameon=False, fontsize=8.5, ncol=3)
    ax_t.set_title("Monthly Revenue Trend: Website vs Mobile vs Total (INR)", fontweight="bold", fontsize=10.5)
    ax_t.grid(axis="y", linestyle="--", alpha=0.35)
    ax_t.spines["top"].set_visible(False)
    ax_t.spines["right"].set_visible(False)

    p6 = SHOTS_DIR / "06_management_dashboard_overview.png"
    fig.savefig(p6, facecolor=fig.get_facecolor())
    plt.close(fig)
    generated.append(p6)

    # 7. Acceptance Test results screenshot
    test_txt = (PROJECT_ROOT / "reports" / "testing_report.txt").read_text(encoding="utf-8")
    p7 = SHOTS_DIR / "07_acceptance_test_results.png"
    _render_text_card("ShopSphere — All 7 Acceptance Tests Execution Report", test_txt, p7, figsize=(11.8, 7.6), font_size=7.8)
    generated.append(p7)

    for g in generated:
        print(f"[OK] Saved screenshot: {g}")
    return generated


if __name__ == "__main__":
    generate_all_screenshots()
