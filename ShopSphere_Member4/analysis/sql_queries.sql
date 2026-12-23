-- ============================================================================
-- ShopSphere E-Commerce Business Intelligence Queries (SQLite Compatible)
-- Owner: Member 4 (Business Analysis and Reporting)
-- Covers all 18 required analytical reports from the specification.
-- ============================================================================

-- 1. Total website orders
SELECT 'WEBSITE' AS source_system, COUNT(*) AS total_orders, ROUND(SUM(total_amount), 2) AS total_order_value
FROM Orders
WHERE source_system = 'WEBSITE';

-- 2. Total mobile application orders
SELECT 'MOBILE' AS source_system, COUNT(*) AS total_orders, ROUND(SUM(total_amount), 2) AS total_order_value
FROM Orders
WHERE source_system = 'MOBILE';

-- 3. Total sales (all non-cancelled orders)
SELECT COUNT(*) AS total_orders,
       ROUND(SUM(total_amount), 2) AS gross_order_value,
       ROUND(SUM(CASE WHEN order_status != 'CANCELLED' THEN total_amount ELSE 0 END), 2) AS total_sales
FROM Orders;

-- 4. Sales by product category
SELECT p.category,
       COUNT(DISTINCT oi.order_id) AS order_count,
       SUM(oi.quantity) AS units_sold,
       ROUND(SUM(oi.line_total), 2) AS category_sales
FROM Order_Items oi
JOIN Products p ON oi.product_id = p.product_id
JOIN Orders o ON oi.order_id = o.order_id
WHERE o.order_status != 'CANCELLED'
GROUP BY p.category
ORDER BY category_sales DESC;

-- 5. Top 10 selling products
SELECT p.product_id,
       p.product_name,
       p.category,
       SUM(oi.quantity) AS units_sold,
       ROUND(SUM(oi.line_total), 2) AS total_revenue
FROM Order_Items oi
JOIN Products p ON oi.product_id = p.product_id
JOIN Orders o ON oi.order_id = o.order_id
WHERE o.order_status != 'CANCELLED'
GROUP BY p.product_id, p.product_name, p.category
ORDER BY total_revenue DESC, units_sold DESC
LIMIT 10;

-- 6. Top 10 customers by purchase value
SELECT c.customer_id,
       c.customer_name,
       c.city,
       COUNT(o.order_id) AS order_count,
       ROUND(SUM(o.total_amount), 2) AS total_purchase_value
FROM Orders o
JOIN Customers c ON o.customer_id = c.customer_id
WHERE o.order_status != 'CANCELLED'
GROUP BY c.customer_id, c.customer_name, c.city
ORDER BY total_purchase_value DESC
LIMIT 10;

-- 7. Daily revenue
SELECT o.order_date,
       COUNT(o.order_id) AS order_count,
       ROUND(SUM(o.total_amount), 2) AS daily_revenue
FROM Orders o
WHERE o.order_status != 'CANCELLED'
GROUP BY o.order_date
ORDER BY o.order_date ASC;

-- 8. Monthly revenue
SELECT substr(o.order_date, 1, 7) AS order_month,
       COUNT(o.order_id) AS order_count,
       ROUND(SUM(CASE WHEN o.source_system = 'WEBSITE' THEN o.total_amount ELSE 0 END), 2) AS website_revenue,
       ROUND(SUM(CASE WHEN o.source_system = 'MOBILE' THEN o.total_amount ELSE 0 END), 2) AS mobile_revenue,
       ROUND(SUM(o.total_amount), 2) AS monthly_revenue
FROM Orders o
WHERE o.order_status != 'CANCELLED'
GROUP BY substr(o.order_date, 1, 7)
ORDER BY order_month ASC;

-- 9. Payment method summary
SELECT payment_method,
       COUNT(*) AS transaction_count,
       SUM(CASE WHEN payment_status = 'SUCCESS' THEN 1 ELSE 0 END) AS successful_count,
       SUM(CASE WHEN payment_status = 'FAILED' THEN 1 ELSE 0 END) AS failed_count,
       ROUND(SUM(CASE WHEN payment_status = 'SUCCESS' THEN payment_amount ELSE 0 END), 2) AS successful_amount
FROM Payments
GROUP BY payment_method
ORDER BY successful_amount DESC;

-- 10. Failed payment report
SELECT p.payment_id,
       p.order_reference,
       p.order_id,
       p.payment_date,
       p.payment_method,
       p.payment_amount,
       p.payment_status
FROM Payments p
WHERE p.payment_status = 'FAILED'
ORDER BY p.payment_date DESC;

-- 11. Cancelled orders
SELECT o.order_id,
       o.source_system,
       o.customer_id,
       o.order_date,
       o.total_amount,
       o.order_status
FROM Orders o
WHERE o.order_status = 'CANCELLED'
ORDER BY o.order_date DESC;

-- 12. Orders pending delivery
SELECT o.order_id,
       o.source_system,
       o.order_date,
       o.order_status,
       COALESCE(d.delivery_status, 'NO_RECORD') AS delivery_status,
       o.total_amount
FROM Orders o
LEFT JOIN Deliveries d ON o.order_id = d.order_id
WHERE o.order_status NOT IN ('CANCELLED', 'RETURNED')
  AND (d.delivery_id IS NULL OR d.delivery_status IN ('PENDING', 'DISPATCHED', 'IN_TRANSIT'))
ORDER BY o.order_date ASC;

-- 13. Delivered versus returned orders
SELECT order_status,
       COUNT(*) AS order_count,
       ROUND(SUM(total_amount), 2) AS total_amount
FROM Orders
WHERE order_status IN ('DELIVERED', 'RETURNED')
GROUP BY order_status;

-- 14. City-wise customer summary
SELECT COALESCE(city, 'Unknown') AS city,
       COUNT(*) AS customer_count
FROM Customers
GROUP BY COALESCE(city, 'Unknown')
ORDER BY customer_count DESC, city ASC;

-- 15. City-wise sales summary
SELECT COALESCE(c.city, 'Unknown') AS city,
       COUNT(DISTINCT o.order_id) AS order_count,
       ROUND(SUM(o.total_amount), 2) AS total_sales
FROM Orders o
LEFT JOIN Customers c ON o.customer_id = c.customer_id
WHERE o.order_status != 'CANCELLED'
GROUP BY COALESCE(c.city, 'Unknown')
ORDER BY total_sales DESC;

-- 16. Products with low stock but high sales
SELECT p.product_id,
       p.product_name,
       p.category,
       p.stock_quantity,
       SUM(oi.quantity) AS units_sold,
       ROUND(SUM(oi.line_total), 2) AS total_revenue
FROM Products p
JOIN Order_Items oi ON p.product_id = oi.product_id
JOIN Orders o ON oi.order_id = o.order_id
WHERE o.order_status != 'CANCELLED'
  AND p.stock_quantity <= 10
GROUP BY p.product_id, p.product_name, p.category, p.stock_quantity
HAVING SUM(oi.quantity) >= 2
ORDER BY p.stock_quantity ASC, units_sold DESC;

-- 17. Repeat customers (2 or more orders)
SELECT c.customer_id,
       c.customer_name,
       c.city,
       COUNT(o.order_id) AS order_count,
       COUNT(DISTINCT o.source_system) AS channels_used,
       ROUND(SUM(o.total_amount), 2) AS total_spent
FROM Customers c
JOIN Orders o ON c.customer_id = o.customer_id
GROUP BY c.customer_id, c.customer_name, c.city
HAVING COUNT(o.order_id) >= 2
ORDER BY order_count DESC, total_spent DESC;

-- 18. Orders where payment amount differs from calculated order amount
SELECT o.order_id,
       o.source_system,
       o.order_date,
       ROUND(o.total_amount, 2) AS calculated_order_amount,
       ROUND(p.payment_amount, 2) AS payment_amount,
       ROUND(o.total_amount - p.payment_amount, 2) AS difference,
       p.payment_status
FROM Orders o
JOIN Payments p ON o.order_id = p.order_id
WHERE ABS(o.total_amount - p.payment_amount) > 0.01
ORDER BY ABS(o.total_amount - p.payment_amount) DESC;
