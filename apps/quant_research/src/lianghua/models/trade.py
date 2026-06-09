"""模拟交易记录模型。"""

from dataclasses import dataclass
from datetime import date

from lianghua.models.types import SIDES, Side
from lianghua.models.validation import _require_finite


@dataclass(frozen=True)
class Trade:
    """一笔模拟交易记录。

    Trade 表示已经在回测中发生的一笔买入或卖出。
    它必须记录价格、数量、成本和原因，方便以后复盘。
    """

    run_id: str
    symbol: str
    trade_date: date
    side: Side
    price: float
    quantity: int
    commission: float
    stamp_tax: float
    slippage: float
    reason: str

    def __post_init__(self) -> None:
        """校验交易记录是否符合基本交易常识。"""
        _require_finite(self.price, self.commission, self.stamp_tax, self.slippage)

        if self.side not in SIDES:
            raise ValueError("side must be one of: buy, sell")

        # 成交价格和成交数量必须为正，否则交易没有意义。
        if self.price <= 0 or self.quantity <= 0:
            raise ValueError("price and quantity must be positive")

        # 交易成本可以为 0，但不能为负。
        if self.commission < 0 or self.stamp_tax < 0 or self.slippage < 0:
            raise ValueError("costs must be non-negative")

        if not self.reason.strip():
            raise ValueError("reason must not be empty")

    @property
    def gross_amount(self) -> float:
        """交易毛金额，不包含手续费、印花税和滑点。"""
        return self.price * self.quantity

    @property
    def total_cost(self) -> float:
        """交易总成本。"""
        return self.commission + self.stamp_tax + self.slippage

    @property
    def cash_effect(self) -> float:
        """交易对现金的影响。

        买入：现金减少，所以返回负数；
        卖出：现金增加，但要扣掉交易成本，所以返回正的净流入。
        """
        if self.side == "buy":
            return -(self.gross_amount + self.total_cost)
        return self.gross_amount - self.total_cost
