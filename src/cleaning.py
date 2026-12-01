"""数据清洗与订单宽表构建。

设计原则：
- 每个函数只做一件事，输入输出都是 DataFrame，方便单独测试。
- 聚合到订单粒度时，要避免一对多 join 造成的「金额重复计算」。
"""

from __future__ import annotations

import pandas as pd

from .config import ORDER_DATE_COLS


def _mode_or_none(s: pd.Series):
    m = s.mode()
    return m.iat[0] if not m.empty else None


def clean_orders(orders: pd.DataFrame) -> pd.DataFrame:
    """解析时间字段，并派生配送时长、是否超时、购买月份。"""
    df = orders.copy()
    for col in ORDER_DATE_COLS:
        df[col] = pd.to_datetime(df[col], errors="coerce")

    df["delivery_days"] = (
        df["order_delivered_customer_date"] - df["order_purchase_timestamp"]
    ).dt.days
    df["estimated_days"] = (
        df["order_estimated_delivery_date"] - df["order_purchase_timestamp"]
    ).dt.days
    df["is_late"] = (
        df["order_delivered_customer_date"] > df["order_estimated_delivery_date"]
    )
    df["purchase_month"] = df["order_purchase_timestamp"].dt.to_period("M").astype("string")
    return df


def aggregate_payments(payments: pd.DataFrame) -> pd.DataFrame:
    """一个订单可能有多条支付记录（信用卡 + 代金券），聚合到订单级。"""
    return payments.groupby("order_id", as_index=False).agg(
        payment_value=("payment_value", "sum"),
        payment_installments=("payment_installments", "max"),
        payment_type=("payment_type", _mode_or_none),
    )


def aggregate_items(order_items: pd.DataFrame) -> pd.DataFrame:
    """订单商品行 → 订单级：商品件数、商品金额、运费、卖家数。"""
    return order_items.groupby("order_id", as_index=False).agg(
        item_count=("order_item_id", "count"),
        product_revenue=("price", "sum"),
        freight_value=("freight_value", "sum"),
        seller_count=("seller_id", "nunique"),
    )


def aggregate_reviews(reviews: pd.DataFrame) -> pd.DataFrame:
    """一个订单可能有多条评价，保留最新一条。"""
    df = reviews.copy()
    df["review_creation_date"] = pd.to_datetime(df["review_creation_date"], errors="coerce")
    df = df.sort_values("review_creation_date").drop_duplicates("order_id", keep="last")
    return df[["order_id", "review_score"]]


def build_order_fact(
    orders: pd.DataFrame,
    order_items: pd.DataFrame,
    payments: pd.DataFrame,
    reviews: pd.DataFrame,
    customers: pd.DataFrame,
) -> pd.DataFrame:
    """构建订单级宽表：一单一行，金额不重复。"""
    orders_clean = clean_orders(orders)

    items_agg = aggregate_items(order_items)
    payments_agg = aggregate_payments(payments)
    reviews_agg = aggregate_reviews(reviews)
    customers_slim = customers[
        ["customer_id", "customer_unique_id", "customer_city", "customer_state"]
    ]

    fact = (
        orders_clean.merge(customers_slim, on="customer_id", how="left")
        .merge(items_agg, on="order_id", how="left")
        .merge(payments_agg, on="order_id", how="left")
        .merge(reviews_agg, on="order_id", how="left")
    )
    fact["order_total"] = fact["product_revenue"].fillna(0) + fact["freight_value"].fillna(0)
    return fact
