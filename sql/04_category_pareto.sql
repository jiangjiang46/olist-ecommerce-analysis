-- 业务问题：收入是否高度集中在少数品类？是否符合帕累托（80/20）法则？
-- 运行方式（项目根目录）：duckdb -c ".read sql/04_category_pareto.sql"

WITH items AS (
    SELECT order_id, product_id, price
    FROM read_csv_auto('data/raw/olist_order_items_dataset.csv')
),
products AS (
    SELECT product_id, product_category_name
    FROM read_csv_auto('data/raw/olist_products_dataset.csv')
),
translation AS (
    SELECT product_category_name, product_category_name_english
    FROM read_csv_auto('data/raw/product_category_name_translation.csv')
),
category AS (
    SELECT
        COALESCE(t.product_category_name_english,
                 p.product_category_name,
                 'unknown')            AS category,
        SUM(i.price)                   AS revenue,
        COUNT(DISTINCT i.order_id)     AS orders
    FROM items i
    LEFT JOIN products p     USING (product_id)
    LEFT JOIN translation t  ON t.product_category_name = p.product_category_name
    GROUP BY 1
)
SELECT
    RANK() OVER (ORDER BY revenue DESC)                                        AS rank,
    category,
    ROUND(revenue, 2)                                                          AS revenue,
    orders,
    ROUND(100.0 * revenue / SUM(revenue) OVER (), 2)                           AS revenue_share_pct,
    ROUND(100.0 * SUM(revenue) OVER (ORDER BY revenue DESC
                                    ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
          / SUM(revenue) OVER (), 2)                                           AS cumulative_share_pct
FROM category
ORDER BY revenue DESC;
