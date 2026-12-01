"""生成项目图表，输出到 reports/figures/。

用法（项目根目录，需先运行 python -m src.pipeline）：
    python -m src.visualize
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd

from .config import DATA_PROCESSED, FIGURES
from .load_data import load_table

# 中文字体，避免图上出现方块
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 150

BLUE = "#80C1FF"
GREEN = "#0AB861"
ORANGE = "#F87454"
RED = "#E8463A"
GRAY = "#9CA3AF"


def plot_monthly_gmv(fact: pd.DataFrame) -> None:
    """月度 GMV（柱）+ 客单价（线）。2016 年订单过少，从 2017 年起看趋势。"""
    valid = fact[fact["order_status"] != "unavailable"]
    monthly = valid.groupby("purchase_month").agg(
        gmv=("product_revenue", "sum"),
        orders=("order_id", "nunique"),
    )
    monthly["aov"] = monthly["gmv"] / monthly["orders"]
    # 剔除首尾不完整月份：2016 年订单极少，2018-09 之后数据被截断
    monthly = monthly[(monthly.index >= "2017-01") & (monthly["orders"] >= 100)]

    fig, ax1 = plt.subplots(figsize=(10, 4.5))
    x = list(range(len(monthly)))
    ax1.bar(x, monthly["gmv"], color=BLUE, label="GMV")
    ax1.set_ylabel("GMV（雷亚尔）")
    ax1.set_xticks(x)
    ax1.set_xticklabels(monthly.index, rotation=45, ha="right", fontsize=8)

    ax2 = ax1.twinx()
    ax2.plot(x, monthly["aov"], color=ORANGE, marker="o", markersize=3, linewidth=1.5, label="客单价")
    ax2.set_ylabel("客单价（雷亚尔）")

    ax1.set_title("月度 GMV 与客单价（2017-01 起）")
    fig.legend(loc="upper left", bbox_to_anchor=(0.08, 0.9), frameon=False)
    fig.tight_layout()
    fig.savefig(FIGURES / "monthly_gmv.png")
    plt.close(fig)


def plot_rfm_segments(rfm: pd.DataFrame) -> None:
    """各客户群的人数占比与消费额占比对比。"""
    order = ["重要价值客户", "重要挽留客户", "高频客户", "新客/潜力客户", "一般客户", "流失预警客户"]
    summary = rfm.groupby("segment").agg(
        customers=("customer_unique_id", "count"),
        monetary=("monetary", "sum"),
    )
    summary["customer_pct"] = summary["customers"] / len(rfm) * 100
    summary["monetary_pct"] = summary["monetary"] / summary["monetary"].sum() * 100
    summary = summary.reindex([s for s in order if s in summary.index])

    x = list(range(len(summary)))
    width = 0.38
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.bar([i - width / 2 for i in x], summary["customer_pct"], width, color=BLUE, label="人数占比")
    ax.bar([i + width / 2 for i in x], summary["monetary_pct"], width, color=GREEN, label="消费额占比")
    ax.set_xticks(x)
    ax.set_xticklabels(summary.index, rotation=20)
    ax.set_ylabel("%")
    ax.set_title("RFM 客户分层：人数占比 vs 消费额占比")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(FIGURES / "rfm_segments.png")
    plt.close(fig)


def plot_category_pareto() -> None:
    """品类收入帕累托：柱状收入 + 累计占比曲线 + 80% 参考线。"""
    items = load_table("order_items")[["product_id", "price"]]
    products = load_table("products")[["product_id", "product_category_name"]]
    trans = load_table("category_translation")

    df = items.merge(products, on="product_id", how="left").merge(
        trans, on="product_category_name", how="left"
    )
    df["category"] = (
        df["product_category_name_english"]
        .fillna(df["product_category_name"])
        .fillna("unknown")
    )
    cat = (
        df.groupby("category", as_index=False)["price"]
        .sum()
        .sort_values("price", ascending=False)
    )
    cat["cum_pct"] = cat["price"].cumsum() / cat["price"].sum() * 100
    top = cat.head(20)

    fig, ax1 = plt.subplots(figsize=(10, 4.5))
    x = list(range(len(top)))
    ax1.bar(x, top["price"], color=BLUE)
    ax1.set_ylabel("收入（雷亚尔）")
    ax1.set_xticks(x)
    ax1.set_xticklabels(top["category"], rotation=60, ha="right", fontsize=7)

    ax2 = ax1.twinx()
    ax2.plot(x, top["cum_pct"], color=RED, marker="o", markersize=3)
    ax2.axhline(80, color=GRAY, linestyle="--", linewidth=0.8)
    ax2.set_ylabel("累计占比 %")
    ax2.set_ylim(0, 105)

    ax1.set_title("品类收入帕累托（前 20 类）")
    fig.tight_layout()
    fig.savefig(FIGURES / "category_pareto.png")
    plt.close(fig)


def main() -> None:
    fact = pd.read_csv(DATA_PROCESSED / "order_fact.csv")
    rfm = pd.read_csv(DATA_PROCESSED / "rfm.csv")

    plot_monthly_gmv(fact)
    plot_rfm_segments(rfm)
    plot_category_pareto()

    print("图表已生成：")
    for p in sorted(FIGURES.glob("*.png")):
        print(" -", p.name)


if __name__ == "__main__":
    main()
