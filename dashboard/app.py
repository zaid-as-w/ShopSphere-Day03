"""
Interactive Streamlit Management Dashboard for ShopSphere (Stage 07).
Owner: Member 5 (Order Reconciliation and Management Dashboard)

Run with:
    streamlit run dashboard/app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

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
from database.db_connection import get_connection
from reconciliation.reconciliation_engine import run_reconciliation

st.set_page_config(
    page_title="ShopSphere Management Dashboard",
    page_icon="🛒",
    layout="wide",
)


@st.cache_data(ttl=60)
def load_dashboard_data() -> tuple[pd.DataFrame, int, int, pd.DataFrame]:
    conn = get_connection()
    try:
        orders_df = pd.read_sql_query(
            """
            SELECT o.order_id,
                   o.source_order_id,
                   o.source_system,
                   o.order_date,
                   o.order_status,
                   o.total_amount,
                   o.data_quality_flag,
                   c.customer_id,
                   COALESCE(c.customer_name, 'Unmatched Customer') AS customer_name,
                   COALESCE(c.city, 'Unknown') AS city,
                   p.product_id,
                   COALESCE(p.product_name, oi.raw_product_ref, 'Unmapped Product') AS product_name,
                   COALESCE(p.category, 'Unknown') AS category,
                   oi.quantity,
                   COALESCE(pay.payment_status, 'NO_RECORD') AS payment_status,
                   COALESCE(pay.payment_method, 'NO_RECORD') AS payment_method,
                   COALESCE(pay.payment_amount, 0.0) AS payment_amount,
                   COALESCE(d.delivery_status, 'NO_RECORD') AS delivery_status,
                   COALESCE(d.courier_partner, 'N/A') AS courier_partner
            FROM Orders o
            LEFT JOIN Customers c ON o.customer_id = c.customer_id
            LEFT JOIN Order_Items oi ON o.order_id = oi.order_id
            LEFT JOIN Products p ON oi.product_id = p.product_id
            LEFT JOIN Payments pay ON o.order_id = pay.order_id
            LEFT JOIN Deliveries d ON o.order_id = d.order_id
            ORDER BY o.order_date ASC
            """,
            conn,
        )
        orders_df["order_date_dt"] = pd.to_datetime(orders_df["order_date"], errors="coerce")
        total_customers = int(conn.execute("SELECT COUNT(*) FROM Customers").fetchone()[0])
        total_products = int(conn.execute("SELECT COUNT(*) FROM Products").fetchone()[0])
    finally:
        conn.close()

    recon_df = run_reconciliation()
    return orders_df, total_customers, total_products, recon_df


def main() -> None:
    st.title("🛒 ShopSphere — Unified E-Commerce Management Dashboard")
    st.caption(
        "Centralized Analytics & Order Reconciliation Platform (SQLite: `shopsphere.db` | "
        "Note: Implemented in Streamlit & Matplotlib as the portable replacement for Power BI)"
    )

    try:
        df, total_customers, total_products, recon_df = load_dashboard_data()
    except Exception as exc:
        st.error(f"Could not load shopsphere.db. Run `python run_pipeline.py` first. Details: {exc}")
        return

    # ── Sidebar Filters ──────────────────────────────────────────────────────
    st.sidebar.header("🔎 Filters")
    min_d = df["order_date_dt"].min().date()
    max_d = df["order_date_dt"].max().date()
    date_range = st.sidebar.date_input("Date Range", value=(min_d, max_d), min_value=min_d, max_value=max_d)

    sources = sorted(df["source_system"].dropna().unique().tolist())
    sel_sources = st.sidebar.multiselect("Source System", options=sources, default=sources)

    cities = sorted(df["city"].dropna().unique().tolist())
    sel_cities = st.sidebar.multiselect("City", options=cities, default=cities)

    categories = sorted(df["category"].dropna().unique().tolist())
    sel_categories = st.sidebar.multiselect("Product Category", options=categories, default=categories)

    statuses = sorted(df["order_status"].dropna().unique().tolist())
    sel_statuses = st.sidebar.multiselect("Order Status", options=statuses, default=statuses)

    # Apply filters
    filtered = df.copy()
    if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
        start_d, end_d = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
        filtered = filtered[(filtered["order_date_dt"] >= start_d) & (filtered["order_date_dt"] <= end_d)]
    filtered = filtered[
        filtered["source_system"].isin(sel_sources)
        & filtered["city"].isin(sel_cities)
        & filtered["category"].isin(sel_categories)
        & filtered["order_status"].isin(sel_statuses)
    ]
    non_cancelled = filtered[filtered["order_status"] != "CANCELLED"]

    # ── KPI Cards ────────────────────────────────────────────────────────────
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total Orders", f"{filtered['order_id'].nunique():,}")
    c2.metric("Total Revenue (Excl. Cancelled)", f"₹{non_cancelled['total_amount'].sum():,.0f}")
    c3.metric("Total Customers", f"{total_customers:,}")
    c4.metric("Total Products", f"{total_products:,}")
    c5.metric("Reconciliation Issues", f"{len(recon_df):,}")

    st.divider()

    # ── Row 1: Channel & Trend ───────────────────────────────────────────────
    col1, col2 = st.columns([1, 1.3])
    with col1:
        st.pyplot(chart_channel_sales(non_cancelled))
    with col2:
        st.pyplot(chart_monthly_revenue(non_cancelled))

    # ── Row 2: Products & Categories ─────────────────────────────────────────
    col3, col4 = st.columns(2)
    with col3:
        st.pyplot(chart_top_products(non_cancelled))
    with col4:
        st.pyplot(chart_category_performance(non_cancelled))

    # ── Row 3: Payment, Delivery & City Analysis ─────────────────────────────
    col5, col6, col7 = st.columns([1, 1, 1.2])
    with col5:
        st.pyplot(chart_status_breakdown(filtered["payment_status"], "Payment Status Summary"))
    with col6:
        st.pyplot(chart_status_breakdown(filtered["delivery_status"], "Delivery Status Summary"))
    with col7:
        st.pyplot(chart_city_sales(non_cancelled))

    st.divider()

    # ── Customer Purchase Analysis ───────────────────────────────────────────
    st.subheader("👥 Customer Purchase Analysis")
    cust_summary = (
        non_cancelled.groupby(["customer_id", "customer_name", "city"], as_index=False)
        .agg(orders=("order_id", "nunique"), total_spent=("total_amount", "sum"))
        .sort_values("total_spent", ascending=False)
        .head(15)
    )
    st.dataframe(cust_summary, use_container_width=True, hide_index=True)

    # ── Reconciliation Section ───────────────────────────────────────────────
    st.subheader("⚠️ Order Reconciliation Issues")
    rc1, rc2 = st.columns([1.2, 1])
    with rc1:
        st.pyplot(chart_reconciliation_issues(recon_df))
    with rc2:
        issue_filter = st.multiselect(
            "Filter Reconciliation Issue Type",
            options=sorted(recon_df["issue_type"].unique().tolist()) if not recon_df.empty else [],
            default=sorted(recon_df["issue_type"].unique().tolist()) if not recon_df.empty else [],
        )
        st.info(
            f"Showing **{len(recon_df[recon_df['issue_type'].isin(issue_filter)])}** "
            f"open reconciliation exception(s) across **6** automated checks."
        )
    st.dataframe(
        recon_df[recon_df["issue_type"].isin(issue_filter)] if not recon_df.empty else recon_df,
        use_container_width=True,
        hide_index=True,
    )


if __name__ == "__main__":
    main()
