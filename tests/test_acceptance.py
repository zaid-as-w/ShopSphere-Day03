"""
Official ShopSphere Data Integration Acceptance Test Suite (Tests 1-7).
Uses isolated temporary SQLite databases so tests are repeatable and safe.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.db_connection import get_connection
from integration.integrate_data import integrate_dataframes
from mapping.customer_mapping import consolidate_customers
from mapping.data_mapping import load_product_mapping, map_product_id
from reconciliation.reconciliation_engine import run_reconciliation


def _base_fixtures() -> dict[str, pd.DataFrame]:
    customers = pd.DataFrame(
        [
            {
                "customer_id": "CUST001",
                "customer_name": "Aarav Sharma",
                "email": "aarav@example.com",
                "mobile_number": "9876500001",
                "city": "Bengaluru",
                "registration_date": "2026-01-10",
                "source_system": "MASTER",
            }
        ]
    )
    products = pd.DataFrame(
        [
            {
                "product_id": "PROD101",
                "product_name": "Wireless Bluetooth Headphones",
                "category": "Electronics",
                "brand": "SoundMax",
                "unit_price": 2500.0,
                "stock_quantity": 10,
            }
        ]
    )
    orders = pd.DataFrame(
        [
            {
                "order_id": "ORD-WEB-WEB1001",
                "source_order_id": "WEB1001",
                "source_system": "WEBSITE",
                "customer_id": "CUST001",
                "raw_customer_ref": "CUST001",
                "product_id": "PROD101",
                "raw_product_ref": "PROD101",
                "order_date": "2026-10-01",
                "quantity": 2,
                "unit_price": 2500.0,
                "total_amount": 5000.0,
                "order_status": "DELIVERED",
                "data_quality_flag": "OK",
            }
        ]
    )
    payments = pd.DataFrame(
        [
            {
                "payment_id": "PAY001",
                "order_reference": "WEB1001",
                "order_id": "ORD-WEB-WEB1001",
                "payment_date": "2026-10-01",
                "payment_method": "UPI",
                "payment_amount": 5000.0,
                "payment_status": "SUCCESS",
            }
        ]
    )
    deliveries = pd.DataFrame(
        [
            {
                "delivery_id": "DEL001",
                "order_reference": "WEB1001",
                "order_id": "ORD-WEB-WEB1001",
                "courier_partner": "BlueDart",
                "dispatch_date": "2026-10-02",
                "delivery_date": "2026-10-05",
                "delivery_status": "DELIVERED",
            }
        ]
    )
    mapping_rows = [
        {"source_code": "ITEM501", "source_system": "MOBILE", "product_id": "PROD101", "notes": "Headphones"}
    ]
    return {
        "customers": customers,
        "products": products,
        "orders": orders,
        "payments": payments,
        "deliveries": deliveries,
        "mapping_rows": mapping_rows,
    }


class TestShopSphereAcceptance(unittest.TestCase):
    """Implements all seven acceptance tests from the Day 03 Hackathon PDF."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp.name) / "test_shopsphere.db"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_01_customer_matching(self) -> None:
        """Test 1: Consolidate same customer across platforms without merging distinct people."""
        records = [
            {
                "customer_id": "WEB_C1",
                "customer_name": "Priya Nair",
                "email": "priya.blr@example.com",
                "mobile_number": "+91-98765 00006",
                "city": "Bengaluru",
                "source_system": "WEBSITE",
            },
            {
                "customer_id": "MOB_C9",
                "customer_name": "Priya Nair",
                "email": "",
                "mobile_number": "09876500006",
                "city": "Bengaluru",
                "source_system": "MOBILE",
            },
            {
                "customer_id": "WEB_C2",
                "customer_name": "Priya Nair",
                "email": "priya.chn@example.com",
                "mobile_number": "9876500019",
                "city": "Chennai",
                "source_system": "WEBSITE",
            },
        ]
        consolidated, ref_map = consolidate_customers(records)
        self.assertEqual(len(consolidated), 2, "Expected 2 distinct people, not 1 or 3")
        self.assertEqual(ref_map["WEB_C1"], ref_map["MOB_C9"], "Same mobile must consolidate")
        self.assertNotEqual(ref_map["WEB_C1"], ref_map["WEB_C2"], "Different people sharing a name must NOT merge")

    def test_02_product_mapping(self) -> None:
        """Test 2: PROD101 and ITEM501 map to the same central product record."""
        pmap = load_product_mapping()
        valid_ids = {"PROD101", "PROD102"}
        pid_web, ok_web = map_product_id("PROD101", pmap, valid_ids)
        pid_mob, ok_mob = map_product_id("ITEM501", pmap, valid_ids)
        self.assertTrue(ok_web and ok_mob)
        self.assertEqual(pid_web, "PROD101")
        self.assertEqual(pid_mob, "PROD101")

    def test_03_duplicate_orders_prevention(self) -> None:
        """Test 3: Repeated ETL runs must not insert duplicate orders."""
        fx = _base_fixtures()
        dup_orders = pd.concat([fx["orders"], fx["orders"]], ignore_index=True)

        integrate_dataframes(
            fx["customers"], fx["products"], dup_orders, fx["payments"], fx["deliveries"],
            product_mapping_rows=fx["mapping_rows"], db_path=self.db_path,
        )
        integrate_dataframes(
            fx["customers"], fx["products"], dup_orders, fx["payments"], fx["deliveries"],
            product_mapping_rows=fx["mapping_rows"], db_path=self.db_path,
        )

        conn = get_connection(self.db_path)
        try:
            order_cnt = conn.execute("SELECT COUNT(*) FROM Orders").fetchone()[0]
            item_cnt = conn.execute("SELECT COUNT(*) FROM Order_Items").fetchone()[0]
        finally:
            conn.close()

        self.assertEqual(order_cnt, 1, "Duplicate orders were inserted!")
        self.assertEqual(item_cnt, 1, "Duplicate order items were inserted!")

    def test_04_payment_mismatch_detection(self) -> None:
        """Test 4: Order amount INR 5,000 vs payment INR 4,500 reports exact INR 500 discrepancy."""
        fx = _base_fixtures()
        fx["payments"].loc[0, "payment_amount"] = 4500.0
        integrate_dataframes(
            fx["customers"], fx["products"], fx["orders"], fx["payments"], fx["deliveries"],
            product_mapping_rows=fx["mapping_rows"], db_path=self.db_path,
        )

        recon = run_reconciliation(db_path=self.db_path)
        mismatches = recon[recon["issue_type"] == "PAYMENT_AMOUNT_MISMATCH"]
        self.assertEqual(len(mismatches), 1)
        desc = mismatches.iloc[0]["issue_description"]
        self.assertIn("500.00", desc)
        self.assertIn("5000.00", mismatches.iloc[0]["expected_value"])
        self.assertIn("4500.00", mismatches.iloc[0]["actual_value"])

    def test_05_missing_delivery_record(self) -> None:
        """Test 5: Identify paid order with no delivery record."""
        fx = _base_fixtures()
        empty_deliveries = fx["deliveries"].iloc[0:0].copy()
        integrate_dataframes(
            fx["customers"], fx["products"], fx["orders"], fx["payments"], empty_deliveries,
            product_mapping_rows=fx["mapping_rows"], db_path=self.db_path,
        )

        recon = run_reconciliation(db_path=self.db_path)
        missing_del = recon[recon["issue_type"] == "MISSING_DELIVERY_FOR_PAID_ORDER"]
        self.assertEqual(len(missing_del), 1)
        self.assertEqual(missing_del.iloc[0]["order_id"], "ORD-WEB-WEB1001")

    def test_06_cancelled_order_with_success_payment(self) -> None:
        """Test 6: Identify cancelled order whose payment status is SUCCESS."""
        fx = _base_fixtures()
        fx["orders"].loc[0, "order_status"] = "CANCELLED"
        integrate_dataframes(
            fx["customers"], fx["products"], fx["orders"], fx["payments"], fx["deliveries"],
            product_mapping_rows=fx["mapping_rows"], db_path=self.db_path,
        )

        recon = run_reconciliation(db_path=self.db_path)
        cancelled_paid = recon[recon["issue_type"] == "CANCELLED_ORDER_PAID"]
        self.assertEqual(len(cancelled_paid), 1)
        self.assertEqual(cancelled_paid.iloc[0]["order_id"], "ORD-WEB-WEB1001")

    def test_07_incremental_data_loading(self) -> None:
        """Test 7: Process only new or changed records; skip unchanged historical records."""
        fx = _base_fixtures()
        # Run 1: Initial load (6 records: 1 cust + 1 prod + 1 map + 1 order + 1 pay + 1 del)
        r1 = integrate_dataframes(
            fx["customers"], fx["products"], fx["orders"], fx["payments"], fx["deliveries"],
            product_mapping_rows=fx["mapping_rows"], db_path=self.db_path,
        )
        self.assertEqual(r1["stats"]["inserted"], 6)
        self.assertEqual(r1["stats"]["updated"], 0)
        self.assertEqual(r1["stats"]["skipped"], 0)

        # Run 2: Exact same data -> all 6 skipped
        r2 = integrate_dataframes(
            fx["customers"], fx["products"], fx["orders"], fx["payments"], fx["deliveries"],
            product_mapping_rows=fx["mapping_rows"], db_path=self.db_path,
        )
        self.assertEqual(r2["stats"]["inserted"], 0)
        self.assertEqual(r2["stats"]["updated"], 0)
        self.assertEqual(r2["stats"]["skipped"], 6)

        # Run 3: Modify 1 existing order + add 1 new order -> 1 updated, 1 inserted, 5 skipped
        orders_v2 = fx["orders"].copy()
        orders_v2.loc[0, "order_status"] = "RETURNED"
        new_order = pd.DataFrame(
            [
                {
                    "order_id": "ORD-MOB-MOB2001",
                    "source_order_id": "MOB2001",
                    "source_system": "MOBILE",
                    "customer_id": "CUST001",
                    "raw_customer_ref": "9876500001",
                    "product_id": "PROD101",
                    "raw_product_ref": "ITEM501",
                    "order_date": "2026-10-05",
                    "quantity": 1,
                    "unit_price": 2500.0,
                    "total_amount": 2500.0,
                    "order_status": "PLACED",
                    "data_quality_flag": "OK",
                }
            ]
        )
        orders_v2 = pd.concat([orders_v2, new_order], ignore_index=True)

        r3 = integrate_dataframes(
            fx["customers"], fx["products"], orders_v2, fx["payments"], fx["deliveries"],
            product_mapping_rows=fx["mapping_rows"], db_path=self.db_path,
        )
        self.assertEqual(r3["stats"]["inserted"], 1)
        self.assertEqual(r3["stats"]["updated"], 1)
        self.assertEqual(r3["stats"]["skipped"], 5)


if __name__ == "__main__":
    unittest.main(verbosity=2)
