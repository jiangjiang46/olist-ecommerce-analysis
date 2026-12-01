-- 业务问题：平台整体经营表现如何？GMV、订单量、客单价、取消率随月份如何变化？
-- 运行方式（项目根目录）：duckdb -c ".read sql/01_business_overview.sql"
-- 说明：DuckDB 可直接读取 CSV，无需建表；语法与 PostgreSQL 基本通用。

WITH orders AS (
    SELECT
        order_id,
        order_status,
        CAST(order_purchase_timestamp AS TIMESTAMP) AS purchase_ts
    FROM read_csv_auto('data/raw/olist_orders_dataset.csv')
),
items AS (
    SELECT
        order_id,
        SUM(price)          AS product_revenue,
        SUM(freight_value)  AS freight
    FROM read_csv_auto('data/raw/olist_order_items_dataset.csv')
    GROUP BY order_id
)
SELECT
    date_trunc('month', o.purchase_ts)                          AS month,
    COUNT(DISTINCT o.order_id)                                  AS orders,
    ROUND(SUM(i.product_revenue), 2)                            AS gmv,
    ROUND(SUM(i.product_revenue) / COUNT(DISTINCT o.order_id), 2) AS aov,
    ROUND(SUM(i.freight), 2)                                    AS freight,
    ROUND(100.0 * COUNT(DISTINCT CASE WHEN o.order_status = 'canceled' THEN o.order_id END)
          / COUNT(DISTINCT o.order_id), 2)                      AS cancel_rate_pct
FROM orders o
LEFT JOIN items i USING (order_id)
WHERE o.order_status <> 'unavailable'          -- 剔除无效订单
GROUP BY 1
ORDER BY 1;
