# ShopSphere — Data Mapping & Standardization Specification

## 1. Website Orders vs Mobile Orders Schema Mapping

| Business Concept | Website Orders (`website_orders.csv`) | Mobile Orders (`mobile_orders.csv`) | Unified Target (`Orders` / `Order_Items`) | Transformation Rule |
|---|---|---|---|---|
| Order ID | `website_order_id` (`WEB1001`) | `mobile_order_id` (`MOB2001`) | `order_id` (`ORD-WEB-WEB1001` / `ORD-MOB-MOB2001`) | Prefix channel code to avoid key collisions |
| Source Lineage | Implicit | Implicit | `source_system` | `'WEBSITE'` or `'MOBILE'` |
| Customer Ref | `customer_id` (`CUST001`) | `customer_mobile` (`+91-98765 00001`) | `customer_id` (FK) + `raw_customer_ref` | Standardize mobile to 10 digits; lookup in `Customers` |
| Product Ref | `product_id` (`PROD101`) | `item_code` (`ITEM501`) | `product_id` (FK) + `raw_product_ref` | Map `ITEM5xx -> PROD1xx` via `mapping/product_mapping.csv` |
| Order Date | `order_date` | `purchase_date` | `order_date` | Parse `YYYY-MM-DD`, `DD/MM/YYYY`, `YYYY/MM/DD`, `DD-Mon-YYYY` -> `YYYY-MM-DD` |
| Quantity | `quantity` | `item_quantity` | `quantity` | Cast to positive integer |
| Unit Price | `unit_price` | `selling_price` | `unit_price` | Cast to non-negative float; negative prices converted to absolute value and flagged |
| Status | `order_status` | `status` | `order_status` | Normalize synonyms (`Completed`/`complete` -> `DELIVERED`, `Canceled` -> `CANCELLED`, `In Progress` -> `CONFIRMED`, `Refunded/Returned` -> `RETURNED`, `pending` -> `PLACED`) |

## 2. Customer Matching Strategy (`mapping/customer_mapping.py`)

Priority order (strictly deterministic to avoid false merges):
1. Exact match on canonical `customer_id`.
2. Exact match on standardized 10-digit `mobile_number` (strips `+91`, leading `0`, hyphens, spaces).
3. Exact match on lowercase trimmed `email`.

**Safeguard:** Never match solely on `customer_name`. For example, `CUST006` (*Priya Nair*, Bengaluru, `9876500006`) and `CUST019` (*Priya Nair*, Chennai, `9876500019`) remain two separate customer records.

## 3. Product Mapping (`mapping/product_mapping.csv`)

20 mobile item codes (`ITEM501`–`ITEM520`) map cleanly to master product IDs (`PROD101`–`PROD120`), verified by Acceptance Test 2 (`ITEM501 -> PROD101`).

## 4. Payment & Delivery Standardization

- **Payment Methods:** `upi` -> `UPI`, `Credit Card` -> `CREDIT_CARD`, `Debit Card` -> `DEBIT_CARD`, `Net Banking` -> `NET_BANKING`, `COD` -> `COD`, `Wallet` -> `WALLET`.
- **Payment Statuses:** `Paid`/`Success`/`SUCCESS` -> `SUCCESS`, `Failed` -> `FAILED`, `Pending` -> `PENDING`, `Refunded` -> `REFUNDED`.
- **Delivery Statuses:** `delivered`/`Delivered` -> `DELIVERED`, `In Transit` -> `IN_TRANSIT`, `Dispatched` -> `DISPATCHED`, `Pending` -> `PENDING`, `Returned` -> `RETURNED`.
