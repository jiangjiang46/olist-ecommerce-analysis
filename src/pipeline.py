"""一键入口：读取 → 清洗 → 宽表 → RFM → 落盘。

用法（在项目根目录）：
    python -m src.pipeline
"""

from __future__ import annotations

from .cleaning import build_order_fact
from .config import DATA_PROCESSED, RAW_FILES, DATA_RAW
from .load_data import load_all
from .rfm import compute_rfm, score_rfm, segment_summary


def _check_files() -> None:
    missing = [f for f in RAW_FILES.values() if not (DATA_RAW / f).exists()]
    if missing:
        raise SystemExit(
            "缺少以下原始数据文件，请先从 Kaggle 下载并放入 data/raw/：\n  - "
            + "\n  - ".join(missing)
        )


def main() -> None:
    _check_files()

    print("[1/5] 读取原始数据 ...")
    tables = load_all()

    print("[2/5] 构建订单宽表 ...")
    fact = build_order_fact(
        orders=tables["orders"],
        order_items=tables["order_items"],
        payments=tables["payments"],
        reviews=tables["reviews"],
        customers=tables["customers"],
    )
    fact.to_csv(DATA_PROCESSED / "order_fact.csv", index=False)
    print(f"      订单宽表 {fact.shape[0]:,} 行 × {fact.shape[1]} 列")

    print("[3/5] 计算 RFM ...")
    rfm = score_rfm(compute_rfm(fact))
    rfm.to_csv(DATA_PROCESSED / "rfm.csv", index=False)
    print(f"      用户数 {len(rfm):,}")

    print("[4/5] 汇总客户分层 ...")
    summary = segment_summary(rfm)
    summary.to_csv(DATA_PROCESSED / "rfm_segment_summary.csv", index=False)

    print("[5/5] 完成，结果已写入 data/processed/\n")
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
