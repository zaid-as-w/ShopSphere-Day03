"""
Transformation helpers for building enriched unified order views.
Owner: Member 3 (Data Mapping, Cleaning and Transformation)
"""

from __future__ import annotations

import pandas as pd


def build_unified_orders_dataset(
    unified_orders: pd.DataFrame,
    payments: pd.DataFrame,
    deliveries: pd.DataFrame,
) -> pd.DataFrame:
    """Enrich unified orders with payment and delivery validation flags."""
    df = unified_orders.copy()

    # Aggregate payments per order
    pay_valid = payments[payments["order_id"].astype(str).str.strip() != ""].copy()
    pay_agg = (
        pay_valid.groupby("order_id", as_index=False)
        .agg(
            payment_count=("payment_id", "count"),
            paid_amount=("payment_amount", "sum"),
            payment_status=("payment_status", "last"),
        )
    )

    del_valid = deliveries[deliveries["order_id"].astype(str).str.strip() != ""].copy()
    del_agg = (
        del_valid.groupby("order_id", as_index=False)
        .agg(
            delivery_count=("delivery_id", "count"),
            delivery_status=("delivery_status", "last"),
        )
    )

    enriched = df.merge(pay_agg, on="order_id", how="left").merge(del_agg, on="order_id", how="left")
    enriched["has_payment"] = enriched["payment_count"].fillna(0).astype(int) > 0
    enriched["has_delivery"] = enriched["delivery_count"].fillna(0).astype(int) > 0
    enriched["paid_amount"] = enriched["paid_amount"].fillna(0.0).round(2)
    enriched["payment_amount_diff"] = (enriched["total_amount"] - enriched["paid_amount"]).round(2)
    enriched["payment_mismatch"] = enriched["has_payment"] & (enriched["payment_amount_diff"].abs() > 0.01)
    return enriched


if __name__ == "__main__":
    from pathlib import Path

    processed = Path(__file__).resolve().parent.parent / "data" / "processed"
    orders_df = pd.read_csv(processed / "unified_orders.csv", dtype={"customer_id": str, "product_id": str})
    payments_df = pd.read_csv(processed / "payments_clean.csv", dtype={"order_id": str})
    deliveries_df = pd.read_csv(processed / "deliveries_clean.csv", dtype={"order_id": str})
    enriched = build_unified_orders_dataset(orders_df, payments_df, deliveries_df)
    print(f"[OK] Enriched unified orders: {len(enriched)} rows")
    print(f"     - Orders without payment : {(~enriched['has_payment']).sum()}")
    print(f"     - Orders without delivery: {(~enriched['has_delivery']).sum()}")
    print(f"     - Payment amount mismatch: {enriched['payment_mismatch'].sum()}")
