"""量化研究系统的核心业务模型。

这个文件定义系统里的“统一数据语言”。

为什么需要统一数据语言：
1. 行情、信号、交易、持仓、策略、回测结果是不同概念，不能混用；
2. 后续导入数据、生成策略信号、执行回测、保存记录时，都依赖这些统一对象；
3. 统一模型可以减少重复字段、减少歧义，也方便测试和复盘。

注意：
- 本文件只定义数据对象和基础校验；
- 不负责读取 CSV；
- 不负责写数据库；
- 不负责执行回测；
- 不负责实盘交易。
"""

from dataclasses import dataclass, field
from datetime import date
from math import isfinite
from types import MappingProxyType
from typing import Literal, Mapping

# 策略信号动作：买入、卖出、持有。
# Literal 的作用是让代码阅读者和类型检查工具都知道 action 只能是这三个值。
Action = Literal["buy", "sell", "hold"]

# 交易方向：买入或卖出。
Side = Literal["buy", "sell"]

# 策略生命周期状态。
# 这些状态用于记录一个策略从想法、草稿、实现、回测到模拟/实盘/停用的过程。
StrategyStatus = Literal[
    "idea",
    "draft",
    "implemented",
    "backtested",
    "reviewed",
    "paper",
    "small_live",
    "live",
    "disabled",
]

# 运行时校验用集合。
# Literal 主要帮助类型阅读；真正运行时仍然要用集合判断输入是否合法。
_ACTIONS = {"buy", "sell", "hold"}
_SIDES = {"buy", "sell"}
_STATUSES = {
    "idea",
    "draft",
    "implemented",
    "backtested",
    "reviewed",
    "paper",
    "small_live",
    "live",
    "disabled",
}


def _require_finite(*values: float) -> None:
    """确保数值不是 NaN 或无穷大。

    为什么要检查：
    - NaN 表示“不是一个数字”；
    - inf 表示无穷大；
    - 这些值如果进入行情、交易或回测结果，会让收益和风险计算失真。
    """
    if not all(isfinite(value) for value in values):
        raise ValueError("numeric fields must be finite")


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


@dataclass(frozen=True)
class Signal:
    """策略生成的买卖建议。

    Signal 不是交易，它只是策略的“建议”。
    例如：双均线策略发现短期均线高于长期均线，于是给出 buy 信号。

    真正是否交易，还要经过后续回测、风控、仓位等模块判断。
    """

    strategy_id: str
    symbol: str
    signal_date: date
    action: Action
    score: float
    reason: str

    def __post_init__(self) -> None:
        """校验策略信号是否可解释、可记录。"""
        _require_finite(self.score)

        # action 只能是 buy、sell、hold，避免出现 strong_buy 这类系统不认识的动作。
        if self.action not in _ACTIONS:
            raise ValueError("action must be one of: buy, sell, hold")

        # score 控制在 -1 到 1 之间，方便以后统一比较信号强弱。
        if not -1.0 <= self.score <= 1.0:
            raise ValueError("score must be between -1.0 and 1.0")

        # 每个信号必须有原因，避免以后无法复盘“为什么买/卖”。
        if not self.reason.strip():
            raise ValueError("reason must not be empty")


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

        if self.side not in _SIDES:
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


@dataclass(frozen=True)
class StrategyDefinition:
    """策略档案。

    StrategyDefinition 记录策略的基本信息，而不是策略的运行结果。
    它回答的问题是：
    - 这个策略叫什么？
    - 策略假设是什么？
    - 当前是什么版本？
    - 参数是什么？
    - 策略处于什么状态？
    """

    strategy_id: str
    name: str
    strategy_type: str
    version: str
    hypothesis: str
    status: StrategyStatus
    params: Mapping[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """校验策略档案，并冻结 params 防止创建后被改。"""
        # dataclass(frozen=True) 只能防止字段被重新赋值，不能自动防止 dict 内部被修改。
        # 因此这里把 params 转成只读 MappingProxyType，确保策略参数留痕后不可被悄悄改掉。
        object.__setattr__(self, "params", MappingProxyType(dict(self.params)))

        if not self.strategy_id.strip():
            raise ValueError("strategy_id must not be empty")
        if not self.name.strip():
            raise ValueError("name must not be empty")
        if not self.hypothesis.strip():
            raise ValueError("hypothesis must not be empty")
        if self.status not in _STATUSES:
            raise ValueError("status must be a supported strategy status")


@dataclass(frozen=True)
class BacktestSummary:
    """一次回测的摘要结果。

    BacktestSummary 不保存每笔交易细节，只保存一次回测的核心结果。
    例如初始资金、最终资产、年化收益、最大回撤、胜率和风险等级。
    """

    run_id: str
    strategy_id: str
    start_date: date
    end_date: date
    initial_cash: float
    final_value: float
    annual_return: float
    max_drawdown: float
    sharpe: float
    win_rate: float
    turnover: float
    trade_count: int
    risk_level: str

    def __post_init__(self) -> None:
        """校验回测摘要是否符合基本财务和统计常识。"""
        _require_finite(
            self.initial_cash,
            self.final_value,
            self.annual_return,
            self.max_drawdown,
            self.sharpe,
            self.win_rate,
            self.turnover,
        )

        if self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date")
        if self.initial_cash <= 0:
            raise ValueError("initial_cash must be positive")
        if self.final_value < 0:
            raise ValueError("final_value must be non-negative")
        if self.trade_count < 0:
            raise ValueError("trade_count must be non-negative")

        # 最大回撤、胜率、换手率在第一版中都按 0 到 1 的比例记录。
        if not 0.0 <= self.max_drawdown <= 1.0:
            raise ValueError("max_drawdown must be between 0.0 and 1.0")
        if not 0.0 <= self.win_rate <= 1.0:
            raise ValueError("win_rate must be between 0.0 and 1.0")
        if not 0.0 <= self.turnover <= 1.0:
            raise ValueError("turnover must be between 0.0 and 1.0")
