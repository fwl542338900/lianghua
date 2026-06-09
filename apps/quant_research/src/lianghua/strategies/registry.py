"""策略注册表。"""

from lianghua.strategies.base import Strategy
from lianghua.strategies.trend import MovingAverageCrossStrategy


class StrategyRegistry:
    """策略注册表。

    注册表把外部配置中的策略名称转换为具体策略对象，便于后续 CLI 或回测模块复用。
    """

    @staticmethod
    def create(name: str, params: dict[str, object]) -> Strategy:
        """按策略名称和参数创建策略实例。"""
        if name == "ma_cross":
            return MovingAverageCrossStrategy(
                short_window=_parse_window_param(params.get("short_window", 5), "short_window"),
                long_window=_parse_window_param(params.get("long_window", 20), "long_window"),
            )

        raise ValueError(f"unknown strategy: {name}")


def _parse_window_param(value: object, name: str) -> int:
    """从外部配置中解析正整数窗口，拒绝会被 int() 静默截断的值。"""
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a positive integer")

    if isinstance(value, int):
        window = value
    elif isinstance(value, str) and value.isdecimal():
        window = int(value)
    else:
        raise ValueError(f"{name} must be a positive integer")

    if window <= 0:
        raise ValueError(f"{name} must be a positive integer")

    return window
