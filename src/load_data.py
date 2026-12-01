"""读取 data/raw 下的原始 CSV，统一处理字段类型。"""

from __future__ import annotations

import pandas as pd

from .config import DATA_RAW, DTYPES, RAW_FILES


def load_table(name: str) -> pd.DataFrame:
    """按逻辑表名读取单个 CSV，例如 load_table("orders")。"""
    if name not in RAW_FILES:
        raise KeyError(f"未知表名 {name!r}，可选：{list(RAW_FILES)}")

    path = DATA_RAW / RAW_FILES[name]
    if not path.exists():
        raise FileNotFoundError(
            f"找不到 {path}\n"
            f"请先从 Kaggle 下载数据集，并把 9 个 CSV 放进 data/raw/。"
        )
    return pd.read_csv(path, dtype=DTYPES.get(name), low_memory=False)


def load_all(tables: list[str] | None = None) -> dict[str, pd.DataFrame]:
    """一次性读取多张表，返回 {表名: DataFrame}。"""
    names = tables or list(RAW_FILES)
    return {name: load_table(name) for name in names}
