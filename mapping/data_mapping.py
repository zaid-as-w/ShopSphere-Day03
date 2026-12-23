"""
Common data mapping and standardization utilities for ShopSphere.
Owner: Member 3 (Data Mapping, Cleaning and Transformation)
"""

from __future__ import annotations

import csv
import re
from datetime import datetime
from pathlib import Path
from typing import Optional

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PRODUCT_MAPPING_PATH = Path(__file__).resolve().parent / "product_mapping.csv"

ORDER_STATUS_MAP: dict[str, str] = {
    "placed": "PLACED",
    "new": "PLACED",
    "pending": "PLACED",
    "confirmed": "CONFIRMED",
    "in progress": "CONFIRMED",
    "processing": "CONFIRMED",
    "shipped": "SHIPPED",
    "dispatched": "SHIPPED",
    "in transit": "SHIPPED",
    "delivered": "DELIVERED",
    "complete": "DELIVERED",
    "completed": "DELIVERED",
    "cancelled": "CANCELLED",
    "canceled": "CANCELLED",
    "returned": "RETURNED",
    "refunded/returned": "RETURNED",
}

PAYMENT_STATUS_MAP: dict[str, str] = {
    "success": "SUCCESS",
    "paid": "SUCCESS",
    "completed": "SUCCESS",
    "failed": "FAILED",
    "failure": "FAILED",
    "declined": "FAILED",
    "pending": "PENDING",
    "processing": "PENDING",
    "refunded": "REFUNDED",
    "reversed": "REFUNDED",
}

PAYMENT_METHOD_MAP: dict[str, str] = {
    "upi": "UPI",
    "credit card": "CREDIT_CARD",
    "credit_card": "CREDIT_CARD",
    "debit card": "DEBIT_CARD",
    "debit_card": "DEBIT_CARD",
    "net banking": "NET_BANKING",
    "net_banking": "NET_BANKING",
    "netbanking": "NET_BANKING",
    "cod": "COD",
    "cash on delivery": "COD",
    "wallet": "WALLET",
}

DELIVERY_STATUS_MAP: dict[str, str] = {
    "pending": "PENDING",
    "dispatched": "DISPATCHED",
    "shipped": "DISPATCHED",
    "in transit": "IN_TRANSIT",
    "in_transit": "IN_TRANSIT",
    "out for delivery": "IN_TRANSIT",
    "delivered": "DELIVERED",
    "returned": "RETURNED",
    "cancelled": "CANCELLED",
    "canceled": "CANCELLED",
    "failed": "FAILED",
}


def standardize_mobile(raw_mobile: Optional[str]) -> Optional[str]:
    """Normalize Indian mobile numbers to a 10-digit string (digits only)."""
    if raw_mobile is None:
        return None
    digits = re.sub(r"\D", "", str(raw_mobile))
    if not digits:
        return None
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if len(digits) == 10:
        return digits
    return digits


def standardize_date(raw_date: Optional[str]) -> Optional[str]:
    """Parse common date formats into ISO YYYY-MM-DD."""
    if raw_date is None:
        return None
    s = str(raw_date).strip()
    if not s:
        return None
    for fmt in (
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%Y/%m/%d",
        "%d-%b-%Y",
        "%d-%B-%Y",
        "%m/%d/%Y",
        "%d-%m-%Y",
    ):
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def standardize_order_status(raw_status: Optional[str]) -> str:
    """Map raw order status variants into the canonical Orders enum."""
    key = str(raw_status or "").strip().lower()
    return ORDER_STATUS_MAP.get(key, "PLACED")


def standardize_payment_status(raw_status: Optional[str]) -> str:
    """Map raw payment status variants into the canonical Payments enum."""
    key = str(raw_status or "").strip().lower()
    return PAYMENT_STATUS_MAP.get(key, "PENDING")


def standardize_payment_method(raw_method: Optional[str]) -> str:
    """Map raw payment method variants into standardized codes."""
    key = str(raw_method or "").strip().lower()
    return PAYMENT_METHOD_MAP.get(key, key.upper().replace(" ", "_") or "UNKNOWN")


def standardize_delivery_status(raw_status: Optional[str]) -> str:
    """Map raw delivery status variants into the canonical Deliveries enum."""
    key = str(raw_status or "").strip().lower()
    return DELIVERY_STATUS_MAP.get(key, "PENDING")


def map_order_id(source_order_id: str, source_system: Optional[str] = None) -> str:
    """Map a source order identifier (WEBxxxx / MOBxxxx) to a unified order_id."""
    ref = str(source_order_id or "").strip().upper()
    if not ref:
        return ""
    if ref.startswith("ORD-WEB-") or ref.startswith("ORD-MOB-"):
        return ref
    sys_name = (source_system or "").strip().upper()
    if sys_name == "WEBSITE" or (not sys_name and ref.startswith("WEB")):
        return f"ORD-WEB-{ref}"
    if sys_name == "MOBILE" or (not sys_name and ref.startswith("MOB")):
        return f"ORD-MOB-{ref}"
    return f"ORD-EXT-{ref}"


def load_product_mapping(mapping_path: Path | str | None = None) -> dict[str, str]:
    """Load source_code -> canonical product_id mapping dictionary."""
    path = Path(mapping_path) if mapping_path else DEFAULT_PRODUCT_MAPPING_PATH
    mapping: dict[str, str] = {}
    if path.exists():
        with path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                src = row["source_code"].strip().upper()
                pid = row["product_id"].strip().upper()
                if src and pid:
                    mapping[src] = pid
    return mapping


def map_product_id(
    raw_ref: str,
    product_mapping: dict[str, str],
    valid_product_ids: set[str],
) -> tuple[Optional[str], bool]:
    """
    Resolve a website product_id or mobile item_code to a canonical product_id.
    Returns (canonical_product_id_or_None, is_valid).
    """
    code = str(raw_ref or "").strip().upper()
    if not code:
        return None, False
    if code in valid_product_ids:
        return code, True
    mapped = product_mapping.get(code)
    if mapped and mapped in valid_product_ids:
        return mapped, True
    return None, False
