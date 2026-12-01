-- 业务问题：用户价值如何分布？用 RFM 把用户分成可运营的群体。
-- 运行方式（项目根目录）：duckdb -c ".read sql/02_rfm_segmentation.sql"
-- 关键点：必须用 customer_unique_id，而不是 customer_id（后者每单都会变）。

WITH orders AS (
    SELECT
        order_id,
        customer_id,
        order_status,
        CAST(order_purchase_timestamp AS TIMESTAMP) AS purchase_ts
    FROM read_csv_auto('data/raw/olist_orders_dataset.csv')
),
customers AS (
    SELECT customer_id, customer_unique_id
    FROM read_csv_auto('data/raw/olist_customers_dataset.csv')
),
payments AS (
    SELECT order_id, SUM(payment_value) AS payment_value
    FROM read_csv_auto('data/raw/olist_order_payments_dataset.csv')
    GROUP BY order_id
),
base AS (
    SELECT
        c.customer_unique_id,
        o.order_id,
        o.purchase_ts,
        COALESCE(p.payment_value, 0) AS payment_value
    FROM orders o
    JOIN customers c USING (customer_id)
    LEFT JOIN payments p USING (order_id)
    WHERE o.order_status = 'delivered'
),
agg AS (
    SELECT
        customer_unique_id,
        MAX(purchase_ts)        AS last_purchase,
        COUNT(DISTINCT order_id) AS frequency,
        ROUND(SUM(payment_value), 2) AS monetary
    FROM base
    GROUP BY customer_unique_id
),
snapshot AS (
    SELECT MAX(last_purchase) + INTERVAL 1 DAY AS snap FROM agg
),
scored AS (
    SELECT
        a.*,
        date_diff('day', CAST(a.last_purchase AS DATE), CAST((SELECT snap FROM snapshot) AS DATE)) AS recency,
        -- R 越小越好：按 recency 升序分桶（桶 1 = 最近购买），再用 6 - 桶号反转成分数
        6 - NTILE(5) OVER (ORDER BY date_diff('day', CAST(a.last_purchase AS DATE), CAST((SELECT snap FROM snapshot) AS DATE)) ASC,
                                    a.customer_unique_id) AS r_score,
        -- 97% 用户只买 1 次，F 用固定阈值而非分位数，避免并列值被随机切开
        CASE
            WHEN a.frequency = 1 THEN 1
            WHEN a.frequency = 2 THEN 2
            WHEN a.frequency = 3 THEN 3
            WHEN a.frequency = 4 THEN 4
            ELSE 5
        END AS f_score,
        NTILE(5) OVER (ORDER BY a.monetary ASC, a.customer_unique_id) AS m_score
    FROM agg a
)
SELECT
    customer_unique_id,
    recency,
    frequency,
    ROUND(monetary, 2)          AS monetary,
    r_score, f_score, m_score,
    (r_score + f_score + m_score) AS rfm_total,
    CASE
        WHEN r_score >= 4 AND f_score >= 2 AND m_score >= 4 THEN '重要价值客户'
        WHEN r_score <= 2 AND m_score >= 4                  THEN '重要挽留客户'
        WHEN f_score >= 3                                   THEN '高频客户'
        WHEN r_score >= 4                                   THEN '新客/潜力客户'
        WHEN r_score <= 2                                   THEN '流失预警客户'
        ELSE '一般客户'
    END                         AS segment
FROM scored
ORDER BY rfm_total DESC;
