-- Одна строка на доставленный заказ. Канал берём из сессии оформления.
CREATE VIEW IF NOT EXISTS v_order_analytics AS
SELECT o.order_id, o.order_date, o.customer_id, c.region, c.loyalty_level,
       s.channel, o.promo_code, o.discount_percent, o.order_amount,
       o.delivery_days, o.customer_rating
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
JOIN sessions s ON s.order_id = o.order_id
WHERE o.status = 'delivered';

-- Одна строка на товарную позицию. Распределяем фактическую сумму заказа
-- пропорционально стоимости строк. Разницу округления относим на первую позицию.
CREATE VIEW IF NOT EXISTS v_item_analytics AS
WITH items AS (
    SELECT i.item_id, i.order_id, p.product_id, p.product_name, p.category,
           i.quantity, p.unit_cost * i.quantity AS cost, o.order_amount,
           ROUND(i.line_amount * o.order_amount / o.gross_amount, 2) AS share_amount
    FROM order_items i
    JOIN products p ON p.product_id = i.product_id
    JOIN orders o ON o.order_id = i.order_id
    WHERE o.status = 'delivered'
)
SELECT item_id, order_id, product_id, product_name, category, quantity, cost,
       share_amount + CASE WHEN item_id = MIN(item_id) OVER (PARTITION BY order_id)
           THEN order_amount - SUM(share_amount) OVER (PARTITION BY order_id)
           ELSE 0 END AS net_revenue
FROM items;
