"""持仓状态模型。"""

from dataclasses import dataclass
from datetime import date

from lianghua.models.validation import _require_finite


@dataclass(frozen=True)
class Position:
    """当前持仓状态。

    Position 表示某只股票当前持有多少股、平均成本是多少。
    它不是交易流水，而是账户在某个时点的状态。
    """

    symbol: str
    quantity: int
    avg_cost: float
    last_buy_date: date | None = None

    def __post_init__(self) -> None:
        """校验持仓状态是否自洽。"""
        _require_finite(self.avg_cost)

        if self.quantity < 0:
            raise ValueError("quantity must be non-negative")
        if self.avg_cost < 0:
            raise ValueError("avg_cost must be non-negative")

        # 空仓时，平均成本必须为 0。
        if self.quantity == 0 and self.avg_cost != 0.0:
            raise ValueError("avg_cost must be zero for empty positions")

        # 有持仓时，平均成本必须大于 0。
        if self.quantity > 0 and self.avg_cost <= 0:
            raise ValueError("avg_cost must be positive for non-empty positions")

    @property
    def is_empty(self) -> bool:
        """是否空仓。"""
        return self.quantity == 0
