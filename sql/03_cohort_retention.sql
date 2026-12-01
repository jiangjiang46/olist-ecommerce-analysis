-- 业务问题：用户按首购月份分群后，后续各月的留存率是多少？
-- 运行方式（项目根目录）：duckdb -c ".read sql/03_cohort_retention.sql"
-- 输出：cohort_month × period 的留存矩阵，period=0 即首购当月。

WITH orders AS (
    SELECT
        o.order_id,
        o.customer_id,
        CAST(o.order_purchase_timestamp AS TIMESTAMP) AS purchase_ts
    FROM read_csv_auto('data/raw/olist_orders_dataset.csv') o
    WHERE o.order_status = 'delivered'
),
customers AS (
    SELECT customer_id, customer_unique_id
    FROM read_csv_auto('data/raw/olist_customers_dataset.csv')
),
base AS (
    SELECT
        c.customer_unique_id,
        date_trunc('month', o.purchase_ts) AS order_month
    FROM orders o
    JOIN customers c USING (customer_id)
),
first_order AS (
    SELECT
        customer_unique_id,
        MIN(order_month) AS cohort_month
    FROM base
    GROUP BY customer_unique_id
),
cohort_size AS (
    SELECT cohort_month, COUNT(*) AS customers
    FROM first_order
    GROUP BY cohort_month
),
activity AS (
    SELECT DISTINCT
        b.customer_unique_id,
        f.cohort_month,
        b.order_month,
        date_diff('month', f.cohort_month, b.order_month) AS period
    FROM base b
    JOIN first_order f USING (customer_unique_id)
)
SELECT
    a.cohort_month,
    a.period,
    COUNT(DISTINCT a.customer_unique_id) AS active_customers,
    cs.customers                          AS cohort_customers,
    ROUND(100.0 * COUNT(DISTINCT a.customer_unique_id) / cs.customers, 2) AS retention_pct
FROM activity a
JOIN cohort_size cs USING (cohort_month)
GROUP BY a.cohort_month, a.period, cs.customers
ORDER BY a.cohort_month, a.period;
