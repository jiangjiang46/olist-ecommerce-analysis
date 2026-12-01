"""项目级常量：路径、文件名、字段类型。只放配置，不放逻辑。"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
FIGURES = ROOT / "reports" / "figures"

for _p in (DATA_PROCESSED, FIGURES):
    _p.mkdir(parents=True, exist_ok=True)

# Kaggle 下载后的原始文件名（保持默认名即可）
RAW_FILES = {
    "customers": "olist_customers_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}

# 必须按字符串读入的字段：邮编前缀有前导零，ID 有大小写
DTYPES = {
    "customers": {"customer_id": "string", "customer_zip_code_prefix": "string"},
    "geolocation": {"geolocation_zip_code_prefix": "string"},
    "order_items": {"order_id": "string", "product_id": "string", "seller_id": "string"},
    "payments": {"order_id": "string", "payment_type": "string"},
    "reviews": {"order_id": "string", "review_id": "string"},
    "orders": {"order_id": "string", "customer_id": "string", "order_status": "string"},
    "products": {"product_id": "string", "product_category_name": "string"},
    "sellers": {"seller_id": "string", "seller_zip_code_prefix": "string"},
    "category_translation": {"product_category_name": "string"},
}

ORDER_DATE_COLS = [
    "order_purchase_timestamp",
    "order_approved_at",
    "order_delivered_carrier_date",
    "order_delivered_customer_date",
    "order_estimated_delivery_date",
]

# 只统计这些状态为「有效成交」
VALID_ORDER_STATUS = {"delivered", "shipped", "invoiced", "processing", "approved"}
