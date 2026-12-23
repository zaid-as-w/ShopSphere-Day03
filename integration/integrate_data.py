"""
Incremental data integration pipeline for ShopSphere (Stage 04).
Owner: Member 1 (Project Architecture, Database & Integration)

Features:
  - Uses SQLite UPSERT (ON CONFLICT ... DO UPDATE) for idempotent loads.
  - Tracks per-record SHA-256 checksums in Source_Record_Checksums so repeated
    runs only insert new records or update modified records (skipping unchanged).
  - Records every execution in ETL_Metadata and ETL_Load_Log.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.db_connection import get_connection, get_db_path, get_table_counts
from database.init_db import init_database

PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
PRODUCT_MAPPING_PATH = PROJECT_ROOT / "mapping" / "product_mapping.csv"


def _clean_str(val: Any) -> Optional[str]:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    s = str(val).strip()
    if s == "" or s.lower() == "nan":
        return None
    return s


def _record_hash(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _upsert_with_cdc(
    conn,
    entity_type: str,
    record_key: str,
    payload: dict[str, Any],
    upsert_sql: str,
    params: tuple[Any, ...],
    now_ts: str,
) -> str:
    """Apply CDC checksum comparison before executing UPSERT. Returns 'inserted', 'updated', or 'skipped'."""
    new_hash = _record_hash(payload)
    row = conn.execute(
        "SELECT record_hash FROM Source_Record_Checksums WHERE entity_type = ? AND record_key = ?",
        (entity_type, record_key),
    ).fetchone()

    if row is not None and row["record_hash"] == new_hash:
        return "skipped"

    conn.execute(upsert_sql, params)
    conn.execute(
        """
        INSERT INTO Source_Record_Checksums (entity_type, record_key, record_hash, last_loaded_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(entity_type, record_key) DO UPDATE SET
            record_hash = excluded.record_hash,
            last_loaded_at = excluded.last_loaded_at
        """,
        (entity_type, record_key, new_hash, now_ts),
    )
    return "inserted" if row is None else "updated"


def load_product_mapping_rows(mapping_path: Path = PRODUCT_MAPPING_PATH) -> list[dict[str, str]]:
    if not mapping_path.exists():
        return []
    with mapping_path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def integrate_dataframes(
    customers_df: pd.DataFrame,
    products_df: pd.DataFrame,
    unified_orders_df: pd.DataFrame,
    payments_df: pd.DataFrame,
    deliveries_df: pd.DataFrame,
    product_mapping_rows: Optional[list[dict[str, str]]] = None,
    db_path: Optional[str | Path] = None,
    job_name: str = "shopsphere_full_etl",
) -> dict[str, Any]:
    """Incrementally load cleaned DataFrames into shopsphere.db using UPSERT + CDC checksums."""
    target = get_db_path(db_path)
    init_database(target, reset=False)
    now_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    stats = {"seen": 0, "inserted": 0, "updated": 0, "skipped": 0}
    per_table: dict[str, dict[str, int]] = {}

    def bump(tbl: str, outcome: str) -> None:
        stats["seen"] += 1
        stats[outcome] += 1
        bucket = per_table.setdefault(tbl, {"inserted": 0, "updated": 0, "skipped": 0})
        bucket[outcome] += 1

    conn = get_connection(target)
    try:
        # 1. Customers
        for _, row in customers_df.iterrows():
            cid = _clean_str(row.get("customer_id"))
            if not cid:
                continue
            payload = {
                "customer_id": cid,
                "customer_name": _clean_str(row.get("customer_name")) or "Unknown",
                "email": _clean_str(row.get("email")),
                "mobile_number": _clean_str(row.get("mobile_number")),
                "city": _clean_str(row.get("city")) or "Unknown",
                "registration_date": _clean_str(row.get("registration_date")),
                "source_system": _clean_str(row.get("source_system")) or "MASTER",
            }
            outcome = _upsert_with_cdc(
                conn,
                "customer",
                cid,
                payload,
                """
                INSERT INTO Customers
                    (customer_id, customer_name, email, mobile_number, city, registration_date, source_system, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(customer_id) DO UPDATE SET
                    customer_name = excluded.customer_name,
                    email = excluded.email,
                    mobile_number = excluded.mobile_number,
                    city = excluded.city,
                    registration_date = excluded.registration_date,
                    source_system = excluded.source_system,
                    updated_at = excluded.updated_at
                """,
                (
                    payload["customer_id"],
                    payload["customer_name"],
                    payload["email"],
                    payload["mobile_number"],
                    payload["city"],
                    payload["registration_date"],
                    payload["source_system"],
                    now_ts,
                ),
                now_ts,
            )
            bump("Customers", outcome)

        # 2. Products
        valid_product_ids: set[str] = set()
        for _, row in products_df.iterrows():
            pid = _clean_str(row.get("product_id"))
            if not pid:
                continue
            valid_product_ids.add(pid)
            payload = {
                "product_id": pid,
                "product_name": _clean_str(row.get("product_name")) or pid,
                "category": _clean_str(row.get("category")) or "General",
                "brand": _clean_str(row.get("brand")),
                "unit_price": round(float(row.get("unit_price") or 0.0), 2),
                "stock_quantity": int(float(row.get("stock_quantity") or 0)),
            }
            outcome = _upsert_with_cdc(
                conn,
                "product",
                pid,
                payload,
                """
                INSERT INTO Products
                    (product_id, product_name, category, brand, unit_price, stock_quantity, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(product_id) DO UPDATE SET
                    product_name = excluded.product_name,
                    category = excluded.category,
                    brand = excluded.brand,
                    unit_price = excluded.unit_price,
                    stock_quantity = excluded.stock_quantity,
                    updated_at = excluded.updated_at
                """,
                (
                    payload["product_id"],
                    payload["product_name"],
                    payload["category"],
                    payload["brand"],
                    payload["unit_price"],
                    payload["stock_quantity"],
                    now_ts,
                ),
                now_ts,
            )
            bump("Products", outcome)

        # 3. Product_Mapping
        for mrow in product_mapping_rows or []:
            src = _clean_str(mrow.get("source_code"))
            pid = _clean_str(mrow.get("product_id"))
            if not src or not pid or pid not in valid_product_ids:
                continue
            payload = {
                "source_code": src,
                "source_system": _clean_str(mrow.get("source_system")) or "MOBILE",
                "product_id": pid,
                "notes": _clean_str(mrow.get("notes")),
            }
            outcome = _upsert_with_cdc(
                conn,
                "product_mapping",
                src,
                payload,
                """
                INSERT INTO Product_Mapping (source_code, source_system, product_id, notes)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(source_code) DO UPDATE SET
                    source_system = excluded.source_system,
                    product_id = excluded.product_id,
                    notes = excluded.notes
                """,
                (payload["source_code"], payload["source_system"], payload["product_id"], payload["notes"]),
                now_ts,
            )
            bump("Product_Mapping", outcome)

        # Gather existing customer IDs for FK safety
        existing_customers = {
            r["customer_id"] for r in conn.execute("SELECT customer_id FROM Customers").fetchall()
        }
        existing_products = {
            r["product_id"] for r in conn.execute("SELECT product_id FROM Products").fetchall()
        }

        # 4. Orders + Order_Items
        loaded_orders: set[str] = set()
        for _, row in unified_orders_df.iterrows():
            oid = _clean_str(row.get("order_id"))
            src_oid = _clean_str(row.get("source_order_id"))
            src_sys = _clean_str(row.get("source_system"))
            if not oid or not src_oid or src_sys not in {"WEBSITE", "MOBILE"}:
                continue

            cid = _clean_str(row.get("customer_id"))
            if cid and cid not in existing_customers:
                cid = None
            pid = _clean_str(row.get("product_id"))
            if pid and pid not in existing_products:
                pid = None

            qty = max(1, int(float(row.get("quantity") or 1)))
            unit_price = max(0.0, round(float(row.get("unit_price") or 0.0), 2))
            total_amount = max(0.0, round(float(row.get("total_amount") or qty * unit_price), 2))
            raw_prod_ref = _clean_str(row.get("raw_product_ref")) or (pid or "UNKNOWN")

            order_payload = {
                "order_id": oid,
                "source_order_id": src_oid,
                "source_system": src_sys,
                "customer_id": cid,
                "raw_customer_ref": _clean_str(row.get("raw_customer_ref")),
                "order_date": _clean_str(row.get("order_date")) or "2026-01-01",
                "order_status": _clean_str(row.get("order_status")) or "PLACED",
                "total_amount": total_amount,
                "data_quality_flag": _clean_str(row.get("data_quality_flag")) or "OK",
                "product_id": pid,
                "raw_product_ref": raw_prod_ref,
                "quantity": qty,
                "unit_price": unit_price,
            }
            outcome = _upsert_with_cdc(
                conn,
                "order",
                oid,
                order_payload,
                """
                INSERT INTO Orders
                    (order_id, source_order_id, source_system, customer_id, raw_customer_ref,
                     order_date, order_status, total_amount, data_quality_flag, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(order_id) DO UPDATE SET
                    source_order_id = excluded.source_order_id,
                    source_system = excluded.source_system,
                    customer_id = excluded.customer_id,
                    raw_customer_ref = excluded.raw_customer_ref,
                    order_date = excluded.order_date,
                    order_status = excluded.order_status,
                    total_amount = excluded.total_amount,
                    data_quality_flag = excluded.data_quality_flag,
                    updated_at = excluded.updated_at
                """,
                (
                    oid,
                    src_oid,
                    src_sys,
                    cid,
                    order_payload["raw_customer_ref"],
                    order_payload["order_date"],
                    order_payload["order_status"],
                    total_amount,
                    order_payload["data_quality_flag"],
                    now_ts,
                ),
                now_ts,
            )
            if outcome != "skipped":
                conn.execute(
                    """
                    INSERT INTO Order_Items
                        (order_id, product_id, raw_product_ref, quantity, unit_price, line_total)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(order_id, raw_product_ref) DO UPDATE SET
                        product_id = excluded.product_id,
                        quantity = excluded.quantity,
                        unit_price = excluded.unit_price,
                        line_total = excluded.line_total
                    """,
                    (oid, pid, raw_prod_ref, qty, unit_price, round(qty * unit_price, 2)),
                )
            loaded_orders.add(oid)
            bump("Orders", outcome)

        all_db_orders = {r["order_id"] for r in conn.execute("SELECT order_id FROM Orders").fetchall()} | loaded_orders

        # 5. Payments
        for _, row in payments_df.iterrows():
            pay_id = _clean_str(row.get("payment_id"))
            if not pay_id:
                continue
            oid = _clean_str(row.get("order_id"))
            if oid and oid not in all_db_orders:
                oid = None
            payload = {
                "payment_id": pay_id,
                "order_reference": _clean_str(row.get("order_reference")) or "",
                "order_id": oid,
                "payment_date": _clean_str(row.get("payment_date")),
                "payment_method": _clean_str(row.get("payment_method")) or "UNKNOWN",
                "payment_amount": max(0.0, round(float(row.get("payment_amount") or 0.0), 2)),
                "payment_status": _clean_str(row.get("payment_status")) or "PENDING",
            }
            outcome = _upsert_with_cdc(
                conn,
                "payment",
                pay_id,
                payload,
                """
                INSERT INTO Payments
                    (payment_id, order_reference, order_id, payment_date, payment_method,
                     payment_amount, payment_status, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(payment_id) DO UPDATE SET
                    order_reference = excluded.order_reference,
                    order_id = excluded.order_id,
                    payment_date = excluded.payment_date,
                    payment_method = excluded.payment_method,
                    payment_amount = excluded.payment_amount,
                    payment_status = excluded.payment_status,
                    updated_at = excluded.updated_at
                """,
                (
                    pay_id,
                    payload["order_reference"],
                    oid,
                    payload["payment_date"],
                    payload["payment_method"],
                    payload["payment_amount"],
                    payload["payment_status"],
                    now_ts,
                ),
                now_ts,
            )
            bump("Payments", outcome)

        # 6. Deliveries
        for _, row in deliveries_df.iterrows():
            del_id = _clean_str(row.get("delivery_id"))
            if not del_id:
                continue
            oid = _clean_str(row.get("order_id"))
            if oid and oid not in all_db_orders:
                oid = None
            payload = {
                "delivery_id": del_id,
                "order_reference": _clean_str(row.get("order_reference")) or "",
                "order_id": oid,
                "courier_partner": _clean_str(row.get("courier_partner")),
                "dispatch_date": _clean_str(row.get("dispatch_date")),
                "delivery_date": _clean_str(row.get("delivery_date")),
                "delivery_status": _clean_str(row.get("delivery_status")) or "PENDING",
            }
            outcome = _upsert_with_cdc(
                conn,
                "delivery",
                del_id,
                payload,
                """
                INSERT INTO Deliveries
                    (delivery_id, order_reference, order_id, courier_partner, dispatch_date,
                     delivery_date, delivery_status, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(delivery_id) DO UPDATE SET
                    order_reference = excluded.order_reference,
                    order_id = excluded.order_id,
                    courier_partner = excluded.courier_partner,
                    dispatch_date = excluded.dispatch_date,
                    delivery_date = excluded.delivery_date,
                    delivery_status = excluded.delivery_status,
                    updated_at = excluded.updated_at
                """,
                (
                    del_id,
                    payload["order_reference"],
                    oid,
                    payload["courier_partner"],
                    payload["dispatch_date"],
                    payload["delivery_date"],
                    payload["delivery_status"],
                    now_ts,
                ),
                now_ts,
            )
            bump("Deliveries", outcome)

        # Record ETL metadata and load audit log
        source_hash = _record_hash({"stats": stats, "per_table": per_table})
        conn.execute(
            """
            INSERT INTO ETL_Metadata
                (job_name, last_successful_load, last_source_hash, records_processed,
                 records_inserted, records_updated, records_skipped, status, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'SUCCESS', ?)
            ON CONFLICT(job_name) DO UPDATE SET
                last_successful_load = excluded.last_successful_load,
                last_source_hash = excluded.last_source_hash,
                records_processed = excluded.records_processed,
                records_inserted = excluded.records_inserted,
                records_updated = excluded.records_updated,
                records_skipped = excluded.records_skipped,
                status = excluded.status,
                updated_at = excluded.updated_at
            """,
            (job_name, now_ts, source_hash, stats["seen"], stats["inserted"], stats["updated"], stats["skipped"], now_ts),
        )
        conn.execute(
            """
            INSERT INTO ETL_Load_Log
                (job_name, run_timestamp, records_seen, records_inserted, records_updated, records_skipped, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                job_name,
                now_ts,
                stats["seen"],
                stats["inserted"],
                stats["updated"],
                stats["skipped"],
                f"Inserted={stats['inserted']}, Updated={stats['updated']}, Skipped={stats['skipped']}",
            ),
        )
        conn.commit()
        final_counts = get_table_counts(conn)
    finally:
        conn.close()

    return {
        "db_path": str(target),
        "run_timestamp": now_ts,
        "stats": stats,
        "per_table": per_table,
        "table_counts": final_counts,
    }


def integrate_from_processed(
    processed_dir: Optional[str | Path] = None,
    db_path: Optional[str | Path] = None,
) -> dict[str, Any]:
    """Load processed CSVs generated by Member 3 into shopsphere.db."""
    base = Path(processed_dir) if processed_dir else PROCESSED_DIR
    required = [
        "customers_clean.csv",
        "products_clean.csv",
        "unified_orders.csv",
        "payments_clean.csv",
        "deliveries_clean.csv",
    ]
    missing = [name for name in required if not (base / name).exists()]
    if missing:
        raise FileNotFoundError(
            f"Processed file(s) missing in {base}: {', '.join(missing)}. Run cleaning/clean_data.py first."
        )

    customers_df = pd.read_csv(base / "customers_clean.csv", dtype=str, keep_default_na=False)
    products_df = pd.read_csv(base / "products_clean.csv", dtype=str, keep_default_na=False)
    unified_orders_df = pd.read_csv(base / "unified_orders.csv", dtype=str, keep_default_na=False)
    payments_df = pd.read_csv(base / "payments_clean.csv", dtype=str, keep_default_na=False)
    deliveries_df = pd.read_csv(base / "deliveries_clean.csv", dtype=str, keep_default_na=False)

    return integrate_dataframes(
        customers_df=customers_df,
        products_df=products_df,
        unified_orders_df=unified_orders_df,
        payments_df=payments_df,
        deliveries_df=deliveries_df,
        product_mapping_rows=load_product_mapping_rows(),
        db_path=db_path,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Incrementally integrate processed ShopSphere data into SQLite.")
    parser.add_argument("--processed-dir", type=str, default=None)
    parser.add_argument("--db-path", type=str, default=None)
    args = parser.parse_args()

    result = integrate_from_processed(processed_dir=args.processed_dir, db_path=args.db_path)
    st = result["stats"]
    print(f"[OK] Incremental integration completed at {result['run_timestamp']}")
    print(f"     Database : {result['db_path']}")
    print(f"     Seen={st['seen']} | Inserted={st['inserted']} | Updated={st['updated']} | Skipped={st['skipped']}")
    for table, cnt in result["table_counts"].items():
        print(f"     - {table:<24}: {cnt} rows")


if __name__ == "__main__":
    main()
