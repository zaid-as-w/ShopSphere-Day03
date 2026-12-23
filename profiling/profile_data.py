"""
Source Data Discovery & Profiling module for ShopSphere.
Owner: Member 2 (Source Data Discovery and Data Profiling)
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SOURCE_DIR = PROJECT_ROOT / "data" / "source"

DATASET_FILES: dict[str, str] = {
    "website_orders": "website_orders.csv",
    "mobile_orders": "mobile_orders.csv",
    "customers": "customers.csv",
    "products": "products.csv",
    "payments": "payments.csv",
    "deliveries": "deliveries.csv",
}

BUSINESS_KEYS: dict[str, str] = {
    "website_orders": "website_order_id",
    "mobile_orders": "mobile_order_id",
    "customers": "customer_id",
    "products": "product_id",
    "payments": "payment_id",
    "deliveries": "delivery_id",
}

DATE_COLUMNS: dict[str, list[str]] = {
    "website_orders": ["order_date"],
    "mobile_orders": ["purchase_date"],
    "customers": ["registration_date"],
    "products": [],
    "payments": ["payment_date"],
    "deliveries": ["dispatch_date", "delivery_date"],
}

NUMERIC_COLUMNS: dict[str, list[str]] = {
    "website_orders": ["quantity", "unit_price"],
    "mobile_orders": ["item_quantity", "selling_price"],
    "customers": [],
    "products": ["unit_price", "stock_quantity"],
    "payments": ["payment_amount"],
    "deliveries": [],
}


def load_source_datasets(source_dir: Path | str | None = None) -> dict[str, pd.DataFrame]:
    """Load all six raw CSV datasets as strings to preserve format anomalies."""
    base = Path(source_dir) if source_dir else SOURCE_DIR
    datasets: dict[str, pd.DataFrame] = {}
    for name, filename in DATASET_FILES.items():
        path = base / filename
        if not path.exists():
            raise FileNotFoundError(f"Required source dataset missing: {path}")
        datasets[name] = pd.read_csv(path, dtype=str, keep_default_na=False)
    return datasets


def _detect_date_format(val: str) -> str:
    s = str(val).strip()
    if not s:
        return "EMPTY"
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return "YYYY-MM-DD"
    if re.fullmatch(r"\d{2}/\d{2}/\d{4}", s):
        return "DD/MM/YYYY"
    if re.fullmatch(r"\d{4}/\d{2}/\d{2}", s):
        return "YYYY/MM/DD"
    if re.fullmatch(r"\d{2}-[A-Za-z]{3}-\d{4}", s):
        return "DD-Mon-YYYY"
    return "OTHER"


def _infer_logical_type(series: pd.Series) -> str:
    non_empty = series.astype(str).str.strip()
    non_empty = non_empty[non_empty != ""]
    if non_empty.empty:
        return "empty"
    if pd.to_numeric(non_empty, errors="coerce").notna().all():
        if non_empty.str.contains(r"\.").any():
            return "float"
        return "integer"
    formats = set(non_empty.map(_detect_date_format))
    if formats - {"OTHER", "EMPTY"} and "OTHER" not in formats:
        return f"date ({', '.join(sorted(formats))})"
    return "string"


def profile_dataset(name: str, df: pd.DataFrame) -> dict[str, Any]:
    """Generate a profiling summary dict for a single source dataset."""
    key_col = BUSINESS_KEYS.get(name)
    exact_dupes = int(df.duplicated().sum())
    key_dupes = int(df.duplicated(subset=[key_col]).sum()) if key_col in df.columns else 0

    col_profiles = []
    total_missing = 0
    for col in df.columns:
        missing_count = int((df[col].astype(str).str.strip() == "").sum())
        total_missing += missing_count
        unique_count = int(df[col].astype(str).str.strip().replace("", pd.NA).dropna().nunique())
        col_profiles.append(
            {
                "dataset": name,
                "column": col,
                "dtype_inferred": _infer_logical_type(df[col]),
                "row_count": len(df),
                "missing_count": missing_count,
                "missing_pct": round((missing_count / len(df) * 100), 2) if len(df) else 0.0,
                "unique_non_null": unique_count,
                "exact_duplicate_rows": exact_dupes,
                "key_duplicate_rows": key_dupes,
                "business_key": key_col or "",
            }
        )

    anomalies: list[str] = []
    for dcol in DATE_COLUMNS.get(name, []):
        if dcol in df.columns:
            fmts = sorted(set(df[dcol].map(_detect_date_format)) - {"EMPTY"})
            if len(fmts) > 1:
                anomalies.append(f"Mixed date formats in '{dcol}': {', '.join(fmts)}")

    for ncol in NUMERIC_COLUMNS.get(name, []):
        if ncol in df.columns:
            nums = pd.to_numeric(df[ncol], errors="coerce")
            neg_cnt = int((nums < 0).sum())
            non_num = int((nums.isna() & (df[ncol].str.strip() != "")).sum())
            if neg_cnt:
                anomalies.append(f"Negative value(s) in '{ncol}': {neg_cnt} row(s)")
            if non_num:
                anomalies.append(f"Non-numeric value(s) in '{ncol}': {non_num} row(s)")

    if exact_dupes:
        anomalies.append(f"Exact duplicate rows detected: {exact_dupes}")
    if key_dupes and key_dupes != exact_dupes:
        anomalies.append(f"Business key '{key_col}' duplicates: {key_dupes}")

    return {
        "name": name,
        "rows": len(df),
        "columns": list(df.columns),
        "business_key": key_col,
        "exact_duplicates": exact_dupes,
        "key_duplicates": key_dupes,
        "total_missing_cells": total_missing,
        "column_profiles": col_profiles,
        "anomalies": anomalies,
    }


def compare_order_structures(web_df: pd.DataFrame, mob_df: pd.DataFrame) -> list[dict[str, str]]:
    """Compare Website Orders and Mobile Orders schemas side-by-side."""
    return [
        {
            "concept": "Order Identifier",
            "website_orders_col": "website_order_id",
            "mobile_orders_col": "mobile_order_id",
            "integration_rule": "Unify into order_id (ORD-WEB-xxxx / ORD-MOB-xxxx)",
        },
        {
            "concept": "Customer Reference",
            "website_orders_col": "customer_id",
            "mobile_orders_col": "customer_mobile",
            "integration_rule": "Standardize mobile & match to Customers.customer_id",
        },
        {
            "concept": "Product Reference",
            "website_orders_col": "product_id",
            "mobile_orders_col": "item_code",
            "integration_rule": "Map ITEM5xx -> PROD1xx via product_mapping.csv",
        },
        {
            "concept": "Order Date",
            "website_orders_col": "order_date",
            "mobile_orders_col": "purchase_date",
            "integration_rule": "Parse mixed formats into ISO YYYY-MM-DD",
        },
        {
            "concept": "Quantity",
            "website_orders_col": "quantity",
            "mobile_orders_col": "item_quantity",
            "integration_rule": "Cast to positive integer",
        },
        {
            "concept": "Unit Price",
            "website_orders_col": "unit_price",
            "mobile_orders_col": "selling_price",
            "integration_rule": "Cast to numeric float >= 0; fix negative prices",
        },
        {
            "concept": "Order Status",
            "website_orders_col": "order_status",
            "mobile_orders_col": "status",
            "integration_rule": "Standardize to uppercase canonical enum",
        },
    ]


def profile_all_datasets(source_dir: Path | str | None = None) -> dict[str, Any]:
    """Run complete profiling across all six source datasets."""
    datasets = load_source_datasets(source_dir)
    profiles = {name: profile_dataset(name, df) for name, df in datasets.items()}
    comparison = compare_order_structures(datasets["website_orders"], datasets["mobile_orders"])

    # Cross-dataset reference checks
    cust_ids = set(datasets["customers"]["customer_id"].str.strip())
    prod_ids = set(datasets["products"]["product_id"].str.strip())
    web_refs = set(datasets["website_orders"]["website_order_id"].str.strip())
    mob_refs = set(datasets["mobile_orders"]["mobile_order_id"].str.strip())
    all_order_refs = web_refs | mob_refs

    pay_refs = set(datasets["payments"]["order_reference"].str.strip())
    del_refs = set(datasets["deliveries"]["order_reference"].str.strip())

    cross_checks = {
        "missing_web_customer_refs": int((datasets["website_orders"]["customer_id"].str.strip() == "").sum()),
        "unknown_web_customer_refs": int(
            datasets["website_orders"]["customer_id"].str.strip().apply(lambda x: x != "" and x not in cust_ids).sum()
        ),
        "unknown_web_product_refs": int(
            datasets["website_orders"]["product_id"].str.strip().apply(lambda x: x not in prod_ids).sum()
        ),
        "orphan_payment_order_refs": sorted(pay_refs - all_order_refs),
        "orphan_delivery_order_refs": sorted(del_refs - all_order_refs),
        "orders_without_payment": sorted(all_order_refs - pay_refs),
        "orders_without_delivery": sorted(all_order_refs - del_refs),
    }

    return {
        "profiles": profiles,
        "order_structure_comparison": comparison,
        "cross_dataset_checks": cross_checks,
        "common_business_keys": BUSINESS_KEYS,
    }


if __name__ == "__main__":
    from profiling.generate_profile_report import generate_profile_reports

    generate_profile_reports()
