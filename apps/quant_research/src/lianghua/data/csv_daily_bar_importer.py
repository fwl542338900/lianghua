"""CSV 日线行情导入。

本模块只负责把外部 CSV 行情读取成系统统一的 Bar 对象。
它不写数据库、不生成策略信号，也不执行回测，方便后续各模块清晰分工。

路径说明：
- data/ 表示数据相关能力；
- csv_daily_bar_importer.py 表示从 CSV 导入日线 Bar。
这样以后查找“CSV 数据从哪里导入”时，可以直接定位到本文件。
"""

from datetime import date
from math import isfinite
from pathlib import Path

import pandas as pd

from lianghua.models import Bar

REQUIRED_DAILY_BAR_COLUMNS = {
    "symbol",
    "trade_date",
    "open",
    "high",
    "low",
    "close",
    "volume",
    "amount",
    "adj_factor",
    "is_suspended",
    "is_limit_up",
    "is_limit_down",
}

_TRUE_VALUES = {"true", "1", "yes", "y"}
_FALSE_VALUES = {"false", "0", "no", "n"}


def _parse_bool(value: object) -> bool:
    """把 CSV 中常见的真假写法转换为 bool。"""
    if isinstance(value, bool):
        return value

    normalized_value = str(value).strip().lower()
    if normalized_value in _TRUE_VALUES:
        return True
    if normalized_value in _FALSE_VALUES:
        return False

    raise ValueError(f"invalid bool value: {value!r}")


def _parse_symbol(value: object) -> str:
    """读取证券代码，拒绝缺失或空白值。"""
    if pd.isna(value):
        raise ValueError("symbol is required")

    symbol = str(value).strip()
    if not symbol:
        raise ValueError("symbol is required")
    return symbol


def _parse_int(value: object, field_name: str) -> int:
    """读取整数数值，避免小数或空值被静默转换。"""
    if pd.isna(value):
        raise ValueError(f"{field_name} is required")

    numeric_value = float(value)
    if not isfinite(numeric_value):
        raise ValueError(f"{field_name} must be finite")
    if not numeric_value.is_integer():
        raise ValueError(f"{field_name} must be an integer")
    return int(numeric_value)


def load_daily_bars_csv(path: str | Path) -> list[Bar]:
    """读取日线行情 CSV，并转换为 Bar 列表。"""
    csv_path = Path(path)
    data_frame = pd.read_csv(csv_path, dtype={"symbol": str})
    missing_columns = sorted(REQUIRED_DAILY_BAR_COLUMNS - set(data_frame.columns))
    if missing_columns:
        raise ValueError(f"missing required columns: {', '.join(missing_columns)}")

    return [
        Bar(
            symbol=_parse_symbol(row["symbol"]),
            trade_date=date.fromisoformat(str(row["trade_date"])),
            open=float(row["open"]),
            high=float(row["high"]),
            low=float(row["low"]),
            close=float(row["close"]),
            volume=_parse_int(row["volume"], "volume"),
            amount=float(row["amount"]),
            adj_factor=float(row["adj_factor"]),
            is_suspended=_parse_bool(row["is_suspended"]),
            is_limit_up=_parse_bool(row["is_limit_up"]),
            is_limit_down=_parse_bool(row["is_limit_down"]),
        )
        for _, row in data_frame.iterrows()
    ]
