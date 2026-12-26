-- 1. Основные показатели только по доставленным заказам
SELECT COUNT(*) AS orders_count, SUM(order_amount) AS revenue,
       ROUND(AVG(order_amount), 2) AS avg_check,
       COUNT(DISTINCT customer_id) AS buyers
FROM v_order_analytics;

-- Медиана. Берём одну или две центральные строки упорядоченного ряда.
WITH ranked AS (
    SELECT order_amount, ROW_NUMBER() OVER (ORDER BY order_amount) AS rn,
           COUNT(*) OVER () AS n
    FROM v_order_analytics
)
SELECT AVG(order_amount) AS median_check FROM ranked
WHERE rn BETWEEN n / 2.0 AND n / 2.0 + 1;

-- 2. Месячная динамика. Для января нет предыдущего месяца.
WITH monthly AS (
    SELECT TO_CHAR(order_date, 'YYYY-MM') AS sales_month,
           SUM(order_amount) AS revenue, COUNT(*) AS orders_count,
           ROUND(AVG(order_amount), 2) AS avg_check
    FROM v_order_analytics
    GROUP BY sales_month
), comparison AS (
    SELECT monthly.*, LAG(revenue) OVER (ORDER BY sales_month) AS prev_revenue
    FROM monthly
)
SELECT *, revenue - prev_revenue AS change_amount,
       ROUND(100 * (revenue - prev_revenue) / NULLIF(prev_revenue, 0), 2) AS change_pct
FROM comparison ORDER BY sales_month;

-- 3. Категории и товары. Себестоимость позиции уже учитывает количество.
SELECT category, SUM(net_revenue) AS revenue, SUM(net_revenue - cost) AS gross_profit,
       RANK() OVER (ORDER BY SUM(net_revenue - cost) DESC) AS profit_rank
FROM v_item_analytics GROUP BY category ORDER BY revenue DESC;

SELECT product_id, product_name, SUM(net_revenue) AS revenue
FROM v_item_analytics GROUP BY product_id, product_name
ORDER BY revenue DESC, product_id LIMIT 5;

SELECT product_id, product_name, SUM(quantity) AS units
FROM v_item_analytics GROUP BY product_id, product_name
ORDER BY units DESC, product_id LIMIT 5;

-- 4. Три товара в каждой категории
WITH ranked AS (
    SELECT category, product_id, product_name, SUM(net_revenue) AS revenue,
           ROW_NUMBER() OVER (PARTITION BY category ORDER BY SUM(net_revenue) DESC, product_id) AS rn
    FROM v_item_analytics GROUP BY category, product_id, product_name
)
SELECT * FROM ranked WHERE rn <= 3 ORDER BY category, rn;

-- 5. Клиенты
SELECT customer_id, SUM(order_amount) AS revenue
FROM v_order_analytics GROUP BY customer_id
ORDER BY revenue DESC, customer_id LIMIT 10;

WITH buyers AS (
    SELECT customer_id, COUNT(*) AS orders_count
    FROM v_order_analytics GROUP BY customer_id
)
SELECT * FROM buyers WHERE orders_count = (SELECT MAX(orders_count) FROM buyers);

-- Показываем оба знаменателя для доли повторных покупок.
WITH buyers AS (
    SELECT customer_id, COUNT(*) AS orders_count
    FROM v_order_analytics GROUP BY customer_id
)
SELECT COUNT(*) FILTER (WHERE orders_count > 1) AS repeat_buyers,
       ROUND(100 * AVG(CASE WHEN orders_count > 1 THEN 1 ELSE 0 END), 2) AS pct_of_buyers,
       ROUND(100.0 * COUNT(*) FILTER (WHERE orders_count > 1) / (SELECT COUNT(*) FROM customers), 2) AS pct_of_customers
FROM buyers;

-- 6. Для конверсии учитываем все созданные заказы, для выручки только доставленные.
SELECT COALESCE(s.channel, 'Неизвестно') AS traffic_channel, COUNT(*) AS sessions_count,
       SUM(s.converted) AS created_orders, ROUND(100 * AVG(s.converted), 2) AS conversion_pct,
       COUNT(o.order_id) AS delivered_orders, SUM(COALESCE(o.order_amount, 0)) AS revenue
FROM sessions s LEFT JOIN v_order_analytics o ON o.order_id = s.order_id
GROUP BY traffic_channel ORDER BY revenue DESC;

-- 7. Сравнение групп не доказывает причинного влияния промокода.
SELECT CASE WHEN promo_code = 'NONE' THEN 'Без промокода' ELSE 'С промокодом' END AS promo,
       COUNT(*) AS orders_count, ROUND(AVG(order_amount), 2) AS avg_check,
       SUM(order_amount) AS revenue
FROM v_order_analytics GROUP BY promo;
