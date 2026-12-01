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
            monetary=("payment_value", "sum"),  # 与 SQL 口径一致：实付金额
        )
    )
    # 按自然日计算间隔，与 SQL 的 date_diff('day', DATE, DATE) 口径一致
    snap_date = pd.Timestamp(snapshot_date).normalize()
    rfm["recency"] = (snap_date - rfm["last_purchase"].dt.normalize()).dt.days
    # 统一保留 2 位小数，避免浮点累加误差影响排序，保证与 SQL 结果一致
    rfm["monetary"] = rfm["monetary"].round(2)
    return rfm


def _quantile_score(df: pd.DataFrame, col: str, q: int, higher_is_better: bool) -> pd.Series:
    """分位数打分 1..q。

    先按「取值 + customer_unique_id」排序再取秩，让并列值有确定的先后顺序，
    保证结果可复现，并与 SQL 里的 NTILE 口径一致。
    """
    ordered = df.sort_values([col, "customer_unique_id"])
    n = len(ordered)
    ranks = pd.Series(range(1, n + 1), index=ordered.index)
    # 与 SQL 的 NTILE 完全一致：前 n % q 个桶多分 1 行
    bucket = (ranks - 1) * q // n + 1
    if not higher_is_better:
        bucket = q + 1 - bucket
    return bucket.astype(int)


def _score_frequency(series: pd.Series) -> pd.Series:
    """F 用固定阈值打分。

    本数据 97% 用户只买过 1 次，若用分位数打分，大量并列值会被随机切进不同桶，
    出现「只买 1 次却得 F=5」的错判，因此按实际次数映射。
    """
    bins = [0, 1, 2, 3, 4, float("inf")]
    return pd.cut(series, bins=bins, labels=[1, 2, 3, 4, 5], right=True).astype(int)


def _segment(row: pd.Series) -> str:
    r, f, m = row["R"], row["F"], row["M"]
    if r >= 4 and f >= 2 and m >= 4:
        return "重要价值客户"
    if r <= 2 and m >= 4:
        return "重要挽留客户"
    if f >= 3:
        return "高频客户"
    if r >= 4:
        return "新客/潜力客户"
    if r <= 2:
        return "流失预警客户"
    return "一般客户"


def score_rfm(rfm: pd.DataFrame, q: int = 5) -> pd.DataFrame:
    """把 R/F/M 转成 1..5 分，并打上客户分层标签。"""
    df = rfm.copy()
    df["R"] = _quantile_score(df, "recency", q, higher_is_better=False)  # 越小越好
    df["F"] = _score_frequency(df["frequency"])
    df["M"] = _quantile_score(df, "monetary", q, higher_is_better=True)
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
