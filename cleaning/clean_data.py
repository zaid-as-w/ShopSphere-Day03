"""
Data cleaning and quality auditing pipeline for ShopSphere (Stage 03).
Owner: Member 3 (Data Mapping, Cleaning and Transformation)
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path
from typing import Any

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from mapping.customer_mapping import build_customer_lookup, match_customer
from mapping.data_mapping import (
    load_product_mapping,
    map_order_id,
    map_product_id,
    standardize_date,
    standardize_delivery_status,
    standardize_mobile,
    standardize_order_status,
    standardize_payment_method,
    standardize_payment_status,
)
from profiling.profile_data import load_source_datasets

PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
REPORTS_DIR = PROJECT_ROOT / "reports"
QUALITY_REPORT_PATH = REPORTS_DIR / "data_quality_report.csv"


def _parse_positive_int(val: Any, default: int = 1) -> tuple[int, bool]:
    try:
        num = int(float(str(val).strip()))
        if num <= 0:
            return abs(num) if num != 0 else default, True
        return num, False
    except (ValueError, TypeError):
        return default, True


def _parse_non_negative_float(val: Any, fallback: float = 0.0) -> tuple[float, bool]:
    try:
        num = float(str(val).strip())
        if num < 0:
            return abs(num), True
        return round(num, 2), False
    except (ValueError, TypeError):
        return round(fallback, 2), True


def clean_all_datasets(
    source_dir: Path | str | None = None,
    processed_dir: Path | str | None = None,
    quality_report_path: Path | str | None = None,
    save_outputs: bool = True,
) -> dict[str, Any]:
    """Clean, deduplicate, standardize, and unify all six source datasets."""
    raw = load_source_datasets(source_dir)
    product_mapping = load_product_mapping()
    quality_log: list[dict[str, Any]] = []

    def log_issue(dataset: str, issue_type: str, count: int, action: str) -> None:
        quality_log.append(
            {
                "dataset": dataset,
                "issue_type": issue_type,
                "affected_records": count,
                "action_taken": action,
            }
        )

    # 1. Clean Customers
    cust_raw = raw["customers"].copy()
    cust_before = len(cust_raw)
    cust_raw["customer_id"] = cust_raw["customer_id"].str.strip().str.upper()
    cust_raw["customer_name"] = cust_raw["customer_name"].str.strip()
    cust_raw["email"] = cust_raw["email"].str.strip().str.lower()
    cust_raw["mobile_number"] = cust_raw["mobile_number"].apply(lambda x: standardize_mobile(x) or "")
    cust_raw["city"] = cust_raw["city"].str.strip().replace("", "Unknown")
    cust_raw["registration_date"] = cust_raw["registration_date"].apply(lambda x: standardize_date(x) or "")
    cust_clean = cust_raw.drop_duplicates(subset=["customer_id"], keep="first").copy()
    cust_clean["source_system"] = "MASTER"
    log_issue("customers", "Duplicate customer_id rows", cust_before - len(cust_clean), "Removed duplicates keeping first")
    log_issue("customers", "Missing emails", int((cust_clean["email"] == "").sum()), "Retained as blank for optional contact")
    log_issue("customers", "Missing cities", int((cust_clean["city"] == "Unknown").sum()), "Imputed with 'Unknown'")

    customer_lookup = build_customer_lookup(cust_clean)

    # 2. Clean Products
    prod_raw = raw["products"].copy()
    prod_before = len(prod_raw)
    prod_raw["product_id"] = prod_raw["product_id"].str.strip().str.upper()
    prod_raw["product_name"] = prod_raw["product_name"].str.strip()
    prod_raw["category"] = prod_raw["category"].str.strip()
    prod_raw["brand"] = prod_raw["brand"].str.strip()
    prod_raw["unit_price"] = prod_raw["unit_price"].apply(lambda x: _parse_non_negative_float(x)[0])
    prod_raw["stock_quantity"] = prod_raw["stock_quantity"].apply(lambda x: _parse_positive_int(x, default=0)[0])
    prod_clean = prod_raw.drop_duplicates(subset=["product_id"], keep="first").copy()
    valid_product_ids = set(prod_clean["product_id"].tolist())
    product_price_map = dict(zip(prod_clean["product_id"], prod_clean["unit_price"]))
    log_issue("products", "Duplicate product_id rows", prod_before - len(prod_clean), "Removed duplicates keeping first")

    # 3. Clean Website Orders
    web_raw = raw["website_orders"].copy()
    web_before = len(web_raw)
    web_raw["website_order_id"] = web_raw["website_order_id"].str.strip().str.upper()
    web_raw = web_raw.drop_duplicates(subset=["website_order_id"], keep="first").copy()
    log_issue("website_orders", "Duplicate order rows", web_before - len(web_raw), "Removed duplicates by website_order_id")

    unified_rows: list[dict[str, Any]] = []
    web_missing_cust = 0
    web_invalid_prod = 0
    web_invalid_price = 0

    for _, row in web_raw.iterrows():
        src_id = row["website_order_id"]
        raw_cust = str(row["customer_id"]).strip()
        cid, _ = match_customer(customer_lookup, customer_id=raw_cust)
        flags: list[str] = []
        if not cid:
            web_missing_cust += 1
            flags.append("MISSING_CUSTOMER")

        raw_prod = str(row["product_id"]).strip().upper()
        pid, prod_ok = map_product_id(raw_prod, product_mapping, valid_product_ids)
        if not prod_ok:
            web_invalid_prod += 1
            flags.append("INVALID_PRODUCT")

        qty, qty_fixed = _parse_positive_int(row["quantity"])
        if qty_fixed:
            flags.append("INVALID_QTY_FIXED")

        fallback_price = float(product_price_map.get(pid, 0.0)) if pid else 0.0
        unit_price, price_fixed = _parse_non_negative_float(row["unit_price"], fallback=fallback_price)
        if price_fixed:
            web_invalid_price += 1
            flags.append("INVALID_AMOUNT_FIXED")

        order_date = standardize_date(row["order_date"]) or "2026-01-01"
        order_status = standardize_order_status(row["order_status"])
        line_total = round(qty * unit_price, 2)

        unified_rows.append(
            {
                "order_id": map_order_id(src_id, "WEBSITE"),
                "source_order_id": src_id,
                "source_system": "WEBSITE",
                "customer_id": cid or "",
                "raw_customer_ref": raw_cust,
                "product_id": pid or "",
                "raw_product_ref": raw_prod,
                "order_date": order_date,
                "quantity": qty,
                "unit_price": unit_price,
                "total_amount": line_total,
                "order_status": order_status,
                "data_quality_flag": ";".join(flags) if flags else "OK",
            }
        )

    log_issue("website_orders", "Missing/unmatched customer references", web_missing_cust, "Flagged as MISSING_CUSTOMER (NULL FK)")
    log_issue("website_orders", "Invalid product references", web_invalid_prod, "Flagged as INVALID_PRODUCT (NULL FK)")
    log_issue("website_orders", "Negative/invalid prices corrected", web_invalid_price, "Converted to absolute numeric value & flagged")

    # 4. Clean Mobile Orders
    mob_raw = raw["mobile_orders"].copy()
    mob_before = len(mob_raw)
    mob_raw["mobile_order_id"] = mob_raw["mobile_order_id"].str.strip().str.upper()
    mob_raw = mob_raw.drop_duplicates(subset=["mobile_order_id"], keep="first").copy()
    log_issue("mobile_orders", "Duplicate order rows", mob_before - len(mob_raw), "Removed duplicates by mobile_order_id")

    mob_missing_cust = 0
    mob_invalid_prod = 0
    mob_invalid_price = 0

    for _, row in mob_raw.iterrows():
        src_id = row["mobile_order_id"]
        raw_mobile = str(row["customer_mobile"]).strip()
        cid, _ = match_customer(customer_lookup, mobile_number=raw_mobile)
        flags = []
        if not cid:
            mob_missing_cust += 1
            flags.append("MISSING_CUSTOMER")

        raw_item = str(row["item_code"]).strip().upper()
        pid, prod_ok = map_product_id(raw_item, product_mapping, valid_product_ids)
        if not prod_ok:
            mob_invalid_prod += 1
            flags.append("INVALID_PRODUCT")

        qty, qty_fixed = _parse_positive_int(row["item_quantity"])
        if qty_fixed:
            flags.append("INVALID_QTY_FIXED")

        fallback_price = float(product_price_map.get(pid, 0.0)) if pid else 0.0
        unit_price, price_fixed = _parse_non_negative_float(row["selling_price"], fallback=fallback_price)
        if price_fixed:
            mob_invalid_price += 1
            flags.append("INVALID_AMOUNT_FIXED")

        order_date = standardize_date(row["purchase_date"]) or "2026-01-01"
        order_status = standardize_order_status(row["status"])
        line_total = round(qty * unit_price, 2)

        unified_rows.append(
            {
                "order_id": map_order_id(src_id, "MOBILE"),
                "source_order_id": src_id,
                "source_system": "MOBILE",
                "customer_id": cid or "",
                "raw_customer_ref": standardize_mobile(raw_mobile) or raw_mobile,
                "product_id": pid or "",
                "raw_product_ref": raw_item,
                "order_date": order_date,
                "quantity": qty,
                "unit_price": unit_price,
                "total_amount": line_total,
                "order_status": order_status,
                "data_quality_flag": ";".join(flags) if flags else "OK",
            }
        )

    log_issue("mobile_orders", "Missing/unmatched customer mobile references", mob_missing_cust, "Flagged as MISSING_CUSTOMER (NULL FK)")
    log_issue("mobile_orders", "Invalid item_code references", mob_invalid_prod, "Flagged as INVALID_PRODUCT (NULL FK)")
    log_issue("mobile_orders", "Negative/invalid prices corrected", mob_invalid_price, "Converted to absolute numeric value & flagged")

    unified_orders_df = pd.DataFrame(unified_rows)
    valid_order_ids = set(unified_orders_df["order_id"].tolist())
    order_amounts = dict(zip(unified_orders_df["order_id"], unified_orders_df["total_amount"]))

    # 5. Clean Payments
    pay_raw = raw["payments"].copy()
    pay_before = len(pay_raw)
    pay_raw["payment_id"] = pay_raw["payment_id"].str.strip().str.upper()
    pay_raw["order_reference"] = pay_raw["order_reference"].str.strip().str.upper()
    pay_raw = pay_raw.drop_duplicates(subset=["payment_id"], keep="first").copy()
    pay_raw["order_id"] = pay_raw["order_reference"].apply(lambda ref: map_order_id(ref) if map_order_id(ref) in valid_order_ids else "")
    pay_raw["payment_date"] = pay_raw["payment_date"].apply(lambda x: standardize_date(x) or "")
    pay_raw["payment_method"] = pay_raw["payment_method"].apply(standardize_payment_method)
    pay_raw["payment_amount"] = pay_raw["payment_amount"].apply(lambda x: _parse_non_negative_float(x)[0])
    pay_raw["payment_status"] = pay_raw["payment_status"].apply(standardize_payment_status)
    log_issue("payments", "Duplicate payment_id rows", pay_before - len(pay_raw), "Removed duplicates by payment_id")
    orphan_pays = int((pay_raw["order_id"] == "").sum())
    log_issue("payments", "Orphan payments without matching order", orphan_pays, "Retained with NULL order_id for reconciliation")

    # Payment amount mismatch check against calculated order amounts
    mismatch_count = 0
    for _, prow in pay_raw.iterrows():
        oid = prow["order_id"]
        if oid and abs(float(prow["payment_amount"]) - float(order_amounts[oid])) > 0.01:
            mismatch_count += 1
    log_issue("payments", "Payment vs calculated order amount mismatches", mismatch_count, "Flagged for reconciliation engine")

    # 6. Clean Deliveries
    del_raw = raw["deliveries"].copy()
    del_before = len(del_raw)
    del_raw["delivery_id"] = del_raw["delivery_id"].str.strip().str.upper()
    del_raw["order_reference"] = del_raw["order_reference"].str.strip().str.upper()
    del_raw = del_raw.drop_duplicates(subset=["delivery_id"], keep="first").copy()
    del_raw["order_id"] = del_raw["order_reference"].apply(lambda ref: map_order_id(ref) if map_order_id(ref) in valid_order_ids else "")
    del_raw["courier_partner"] = del_raw["courier_partner"].str.strip()
    del_raw["dispatch_date"] = del_raw["dispatch_date"].apply(lambda x: standardize_date(x) or "")
    del_raw["delivery_date"] = del_raw["delivery_date"].apply(lambda x: standardize_date(x) or "")
    del_raw["delivery_status"] = del_raw["delivery_status"].apply(standardize_delivery_status)
    log_issue("deliveries", "Duplicate delivery_id rows", del_before - len(del_raw), "Removed duplicates by delivery_id")

    # Enrich unified orders with payment & delivery status indicators
    pay_order_set = set(pay_raw.loc[pay_raw["order_id"] != "", "order_id"])
    del_order_set = set(del_raw.loc[del_raw["order_id"] != "", "order_id"])
    orders_no_pay = int((~unified_orders_df["order_id"].isin(pay_order_set)).sum())
    orders_no_del = int((~unified_orders_df["order_id"].isin(del_order_set)).sum())
    log_issue("unified_orders", "Orders without payment records", orders_no_pay, "Flagged for reconciliation engine")
    log_issue("unified_orders", "Orders without delivery records", orders_no_del, "Flagged for reconciliation engine")

    if save_outputs:
        out_dir = Path(processed_dir) if processed_dir else PROCESSED_DIR
        out_dir.mkdir(parents=True, exist_ok=True)
        cust_clean.to_csv(out_dir / "customers_clean.csv", index=False)
        prod_clean.to_csv(out_dir / "products_clean.csv", index=False)
        unified_orders_df.to_csv(out_dir / "unified_orders.csv", index=False)
        pay_raw.to_csv(out_dir / "payments_clean.csv", index=False)
        del_raw.to_csv(out_dir / "deliveries_clean.csv", index=False)

        qr_path = Path(quality_report_path) if quality_report_path else QUALITY_REPORT_PATH
        qr_path.parent.mkdir(parents=True, exist_ok=True)
        with qr_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["dataset", "issue_type", "affected_records", "action_taken"])
            writer.writeheader()
            writer.writerows(quality_log)

        print(f"[OK] Saved processed datasets to : {out_dir}")
        print(f"[OK] Saved data quality report  : {qr_path}")

    return {
        "customers": cust_clean,
        "products": prod_clean,
        "unified_orders": unified_orders_df,
        "payments": pay_raw,
        "deliveries": del_raw,
        "quality_log": quality_log,
    }


if __name__ == "__main__":
    clean_all_datasets()
