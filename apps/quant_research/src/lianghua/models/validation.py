"""核心业务模型共享的校验和冻结辅助函数。"""

from math import isfinite
from types import MappingProxyType
from typing import Mapping


def _require_finite(*values: float) -> None:
    """确保数值不是 NaN 或无穷大。

    为什么要检查：
    - NaN 表示“不是一个数字”；
    - inf 表示无穷大；
    - 这些值如果进入行情、交易或回测结果，会让收益和风险计算失真。
    """
    if not all(isfinite(value) for value in values):
        raise ValueError("numeric fields must be finite")


def _deep_freeze(value: object) -> object:
    """递归冻结嵌套参数，防止列表或字典在创建后被修改。"""
    if isinstance(value, Mapping):
        return MappingProxyType({key: _deep_freeze(item) for key, item in value.items()})
    if isinstance(value, list):
        return tuple(_deep_freeze(item) for item in value)
    if isinstance(value, tuple):
        return tuple(_deep_freeze(item) for item in value)
    return value
