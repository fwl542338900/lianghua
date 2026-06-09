"""日线行情模型。"""

from dataclasses import dataclass
from datetime import date

from lianghua.models.validation import _require_finite


@dataclass(frozen=True)
class Bar:
    """一只股票某一天的日线行情。

    通俗理解：
    一条 Bar 就是一行 K 线数据，例如 600000 在 2024-01-02 的开盘价、收盘价、成交量等。

    frozen=True 表示创建后不允许随意修改，避免历史行情在程序运行中被意外改掉。
    """

    symbol: str
    trade_date: date
    open: float
    high: float
    low: float
    close: float
    volume: int
    amount: float
    adj_factor: float = 1.0
    is_suspended: bool = False
    is_limit_up: bool = False
    is_limit_down: bool = False

    def __post_init__(self) -> None:
        """校验日线行情是否符合基本常识。"""
        prices = (self.open, self.high, self.low, self.close)
        _require_finite(*prices, self.amount, self.adj_factor)

        # 开盘、最高、最低、收盘价格都必须大于 0。
        if any(price <= 0 for price in prices):
            raise ValueError("prices must be positive")

        # 最高价不能低于开盘价、收盘价或最低价。
        if self.high < max(self.open, self.close, self.low):
            raise ValueError("high must be >= max(open, close, low)")

        # 最低价不能高于开盘价、收盘价或最高价。
        if self.low > min(self.open, self.close, self.high):
            raise ValueError("low must be <= min(open, close, high)")

        # 成交量和成交额不能为负。
        if self.volume < 0 or self.amount < 0:
            raise ValueError("volume and amount must be non-negative")

        # 复权因子必须大于 0，否则复权价格无法计算。
        if self.adj_factor <= 0:
            raise ValueError("adj_factor must be positive")
