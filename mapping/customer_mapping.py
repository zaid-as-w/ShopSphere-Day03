"""
Cross-platform customer matching and deduplication module for ShopSphere.
Owner: Member 3 (Data Mapping, Cleaning and Transformation)

Matching rules (designed to avoid false merges):
  1. Exact match on canonical customer_id.
  2. Exact match on standardized 10-digit mobile number.
  3. Exact match on normalized lowercase email address.
  NOTE: Never match solely by customer_name, because two different people can
        share the exact same name (e.g., two Priya Nairs in different cities).
"""

from __future__ import annotations

from typing import Optional

import pandas as pd

from mapping.data_mapping import standardize_mobile


def build_customer_lookup(customers_df: pd.DataFrame) -> dict[str, dict[str, str]]:
    """Build deterministic lookup tables by ID, standardized mobile, and email."""
    by_id: dict[str, str] = {}
    by_mobile: dict[str, str] = {}
    by_email: dict[str, str] = {}

    for _, row in customers_df.iterrows():
        cid = str(row.get("customer_id", "")).strip().upper()
        if not cid:
            continue
        by_id[cid] = cid

        mob = standardize_mobile(row.get("mobile_number", ""))
        if mob and len(mob) == 10 and mob not in by_mobile:
            by_mobile[mob] = cid

        email = str(row.get("email", "")).strip().lower()
        if email and "@" in email and email not in by_email:
            by_email[email] = cid

    return {"by_id": by_id, "by_mobile": by_mobile, "by_email": by_email}


def match_customer(
    lookup: dict[str, dict[str, str]],
    customer_id: Optional[str] = None,
    mobile_number: Optional[str] = None,
    email: Optional[str] = None,
) -> tuple[Optional[str], str]:
    """
    Resolve a customer reference to a canonical customer_id.
    Returns (canonical_customer_id_or_None, match_method).
    """
    if customer_id:
        cid = str(customer_id).strip().upper()
        if cid in lookup["by_id"]:
            return lookup["by_id"][cid], "CUSTOMER_ID"

    if mobile_number:
        mob = standardize_mobile(mobile_number)
        if mob and mob in lookup["by_mobile"]:
            return lookup["by_mobile"][mob], "MOBILE_NUMBER"

    if email:
        em = str(email).strip().lower()
        if em in lookup["by_email"]:
            return lookup["by_email"][em], "EMAIL"

    return None, "UNMATCHED"


def consolidate_customers(records: list[dict[str, str]]) -> tuple[list[dict[str, str]], dict[str, str]]:
    """
    Consolidate customer records from multiple systems without merging distinct people.
    Returns (consolidated_customers, source_ref_to_canonical_id_map).
    """
    consolidated: list[dict[str, str]] = []
    ref_map: dict[str, str] = {}
    by_mobile: dict[str, str] = {}
    by_email: dict[str, str] = {}

    for rec in records:
        src_id = str(rec.get("customer_id", "")).strip().upper()
        name = str(rec.get("customer_name", "")).strip()
        email = str(rec.get("email", "")).strip().lower()
        mob = standardize_mobile(rec.get("mobile_number", "")) or ""
        city = str(rec.get("city", "")).strip()

        matched_id: Optional[str] = None
        if mob and mob in by_mobile:
            matched_id = by_mobile[mob]
        elif email and "@" in email and email in by_email:
            matched_id = by_email[email]

        if matched_id:
            if src_id:
                ref_map[src_id] = matched_id
            # Enrich missing email/city on the canonical record if blank
            for existing in consolidated:
                if existing["customer_id"] == matched_id:
                    if not existing.get("email") and email:
                        existing["email"] = email
                        by_email[email] = matched_id
                    if not existing.get("mobile_number") and mob:
                        existing["mobile_number"] = mob
                        by_mobile[mob] = matched_id
                    if not existing.get("city") and city:
                        existing["city"] = city
                    break
        else:
            canonical_id = src_id or f"CUST_AUTO_{len(consolidated) + 1:03d}"
            entry = {
                "customer_id": canonical_id,
                "customer_name": name,
                "email": email,
                "mobile_number": mob,
                "city": city,
                "registration_date": str(rec.get("registration_date", "")).strip(),
                "source_system": str(rec.get("source_system", "MASTER")).strip().upper(),
            }
            consolidated.append(entry)
            if src_id:
                ref_map[src_id] = canonical_id
            if mob:
                by_mobile[mob] = canonical_id
            if email and "@" in email:
                by_email[email] = canonical_id

    return consolidated, ref_map
