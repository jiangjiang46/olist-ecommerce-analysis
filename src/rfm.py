"""RFM 用户价值分群。

注意：Olist 的 customer_id 是「每笔订单一个」，同一用户多次下单会变。
做用户级分析必须用 customer_unique_id。
"""

from __future__ import annotations

import pandas as pd


def compute_rfm(fact: pd.DataFrame, snapshot_date: pd.Timestamp | None = None) -> pd.DataFrame:
    """基于订单宽表计算每个用户（customer_unique_id）的 R / F / M 原始值。"""
    df = fact[fact["order_status"] == "delivered"].copy()
    df = df.dropna(subset=["order_purchase_timestamp", "customer_unique_id"])

    if df.empty:
        raise ValueError("没有可用的已送达订单，请检查数据或 order_status 字段。")

    if snapshot_date is None:
        snapshot_date = df["order_purchase_timestamp"].max() + pd.Timedelta(days=1)

    rfm = (
        df.groupby("customer_unique_id", as_index=False)
        .agg(
            last_purchase=("order_purchase_timestamp", "max"),
            frequency=("order_id", "nunique"),
            monetary=("order_total", "sum"),
        )
    )
    rfm["recency"] = (snapshot_date - rfm["last_purchase"]).dt.days
    return rfm


def _score(series: pd.Series, q: int, higher_is_better: bool) -> pd.Series:
    """分位数打分 1..q。用 rank + qcut，避免大量相同值时 qcut 报错。"""
    ranks = series.rank(method="first")
    labels = list(range(1, q + 1)) if higher_is_better else list(range(q, 0, -1))
    return pd.qcut(ranks, q, labels=labels).astype(int)


def _segment(row: pd.Series) -> str:
    r, f, m = row["R"], row["F"], row["M"]
    if r >= 4 and f >= 4 and m >= 4:
        return "重要价值客户"
    if r >= 4 and f <= 2:
        return "新客/潜力客户"
    if r <= 2 and f >= 3 and m >= 3:
        return "重要挽留客户"
    if r <= 2:
        return "流失预警客户"
    if f >= 4:
        return "高频客户"
    return "一般客户"


def score_rfm(rfm: pd.DataFrame, q: int = 5) -> pd.DataFrame:
    """把 R/F/M 转成 1..5 分，并打上客户分层标签。"""
    df = rfm.copy()
    df["R"] = _score(df["recency"], q, higher_is_better=False)  # 越小越好
    df["F"] = _score(df["frequency"], q, higher_is_better=True)
    df["M"] = _score(df["monetary"], q, higher_is_better=True)
    df["RFM_total"] = df["R"] + df["F"] + df["M"]
    df["segment"] = df.apply(_segment, axis=1)
    return df


def segment_summary(rfm_scored: pd.DataFrame) -> pd.DataFrame:
    """各客户群的规模、占比与平均价值，按用户数降序。"""
    total = len(rfm_scored)
    summary = (
        rfm_scored.groupby("segment", as_index=False)
        .agg(
            customers=("customer_unique_id", "count"),
            avg_recency=("recency", "mean"),
            avg_frequency=("frequency", "mean"),
            avg_monetary=("monetary", "mean"),
            total_monetary=("monetary", "sum"),
        )
    )
    summary["customer_share_pct"] = (summary["customers"] / total * 100).round(2)
    summary["monetary_share_pct"] = (
        summary["total_monetary"] / summary["total_monetary"].sum() * 100
    ).round(2)
    summary = summary.sort_values("customers", ascending=False)
    return summary.round(2)
