"""
Reusable Matplotlib chart builders for the ShopSphere Management Dashboard.
Owner: Member 5 (Order Reconciliation and Management Dashboard)
"""

from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

PRIMARY = "#2563EB"
SECONDARY = "#0D9488"
ACCENT = "#F59E0B"
DANGER = "#DC2626"
MUTED = "#64748B"
PALETTE = [PRIMARY, SECONDARY, ACCENT, "#7C3AED", "#EC4899", "#10B981"]


def _style_ax(ax, title: str, xlabel: str = "", ylabel: str = "") -> None:
    ax.set_title(title, fontsize=11, fontweight="bold", pad=10, color="#0F172A")
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=9, color="#334155")
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=9, color="#334155")
    ax.grid(axis="y", linestyle="--", alpha=0.35, color="#94A3B8")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(labelsize=8.5, colors="#334155")


def chart_channel_sales(df: pd.DataFrame) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(5.5, 3.6), dpi=120)
    data = df.groupby("source_system")["total_amount"].sum().reindex(["WEBSITE", "MOBILE"]).fillna(0)
    bars = ax.bar(data.index, data.values, color=[PRIMARY, SECONDARY], width=0.52)
    for bar, val in zip(bars, data.values):
        ax.text(bar.get_x() + bar.get_width() / 2, val, f"₹{val:,.0f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    _style_ax(ax, "Website vs Mobile Sales (INR)", "Source System", "Sales (INR)")
    fig.tight_layout()
    return fig


def chart_monthly_revenue(df: pd.DataFrame) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(6.8, 3.6), dpi=120)
    if not df.empty:
        tmp = df.copy()
        tmp["month"] = tmp["order_date"].astype(str).str.slice(0, 7)
        pivot = tmp.pivot_table(index="month", columns="source_system", values="total_amount", aggfunc="sum", fill_value=0)
        pivot = pivot.sort_index()
        total = pivot.sum(axis=1)
        ax.plot(pivot.index, total.values, marker="o", linewidth=2.4, color=PRIMARY, label="Total Revenue")
        if "WEBSITE" in pivot.columns:
            ax.plot(pivot.index, pivot["WEBSITE"].values, marker="s", linestyle="--", linewidth=1.6, color="#1D4ED8", label="Website")
        if "MOBILE" in pivot.columns:
            ax.plot(pivot.index, pivot["MOBILE"].values, marker="^", linestyle="--", linewidth=1.6, color=SECONDARY, label="Mobile")
        ax.legend(fontsize=8, frameon=False)
        ax.tick_params(axis="x", rotation=25)
    _style_ax(ax, "Monthly Revenue Trend (INR)", "Month", "Revenue (INR)")
    fig.tight_layout()
    return fig


def chart_top_products(df: pd.DataFrame, top_n: int = 8) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(6.4, 3.8), dpi=120)
    sub = df.dropna(subset=["product_name"])
    if not sub.empty:
        top = sub.groupby("product_name")["total_amount"].sum().sort_values(ascending=True).tail(top_n)
        bars = ax.barh(top.index, top.values, color=SECONDARY)
        for bar, val in zip(bars, top.values):
            ax.text(val, bar.get_y() + bar.get_height() / 2, f" ₹{val:,.0f}", va="center", fontsize=8)
    _style_ax(ax, f"Top {top_n} Selling Products by Revenue", "Revenue (INR)")
    ax.grid(axis="x", linestyle="--", alpha=0.35, color="#94A3B8")
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    return fig


def chart_category_performance(df: pd.DataFrame) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(5.8, 3.8), dpi=120)
    sub = df.dropna(subset=["category"])
    if not sub.empty:
        cat = sub.groupby("category")["total_amount"].sum().sort_values(ascending=False)
        bars = ax.bar(cat.index, cat.values, color=PALETTE[: len(cat)])
        for bar, val in zip(bars, cat.values):
            ax.text(bar.get_x() + bar.get_width() / 2, val, f"₹{val:,.0f}", ha="center", va="bottom", fontsize=7.5, rotation=0)
        ax.tick_params(axis="x", rotation=25)
    _style_ax(ax, "Sales by Product Category", "Category", "Revenue (INR)")
    fig.tight_layout()
    return fig


def chart_status_breakdown(series: pd.Series, title: str, colors: list[str] | None = None) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(5.0, 3.4), dpi=120)
    counts = series.fillna("NO_RECORD").value_counts()
    if not counts.empty:
        use_colors = (colors or PALETTE)[: len(counts)]
        wedges, _, autotexts = ax.pie(
            counts.values,
            labels=counts.index,
            autopct="%1.0f%%",
            startangle=140,
            colors=use_colors,
            pctdistance=0.72,
            textprops={"fontsize": 8},
        )
        centre = plt.Circle((0, 0), 0.48, fc="white")
        ax.add_artist(centre)
        for t in autotexts:
            t.set_color("white")
            t.set_fontweight("bold")
    ax.set_title(title, fontsize=11, fontweight="bold", pad=10, color="#0F172A")
    fig.tight_layout()
    return fig


def chart_reconciliation_issues(recon_df: pd.DataFrame) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(6.4, 3.4), dpi=120)
    if not recon_df.empty:
        counts = recon_df["issue_type"].value_counts().sort_values(ascending=True)
        bars = ax.barh(counts.index, counts.values, color=DANGER)
        for bar, val in zip(bars, counts.values):
            ax.text(val + 0.05, bar.get_y() + bar.get_height() / 2, str(int(val)), va="center", fontsize=8.5, fontweight="bold")
    _style_ax(ax, "Reconciliation Exceptions by Issue Type", "Issue Count")
    ax.grid(axis="x", linestyle="--", alpha=0.35, color="#94A3B8")
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    return fig


def chart_city_sales(df: pd.DataFrame, top_n: int = 8) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(5.8, 3.6), dpi=120)
    sub = df.copy()
    sub["city"] = sub["city"].fillna("Unknown")
    top = sub.groupby("city")["total_amount"].sum().sort_values(ascending=False).head(top_n)
    bars = ax.bar(top.index, top.values, color=PRIMARY)
    for bar, val in zip(bars, top.values):
        ax.text(bar.get_x() + bar.get_width() / 2, val, f"₹{val:,.0f}", ha="center", va="bottom", fontsize=7.5)
    ax.tick_params(axis="x", rotation=25)
    _style_ax(ax, "Top Cities by Sales (INR)", "City", "Revenue (INR)")
    fig.tight_layout()
    return fig
