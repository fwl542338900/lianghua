"""策略信号模型。"""

from dataclasses import dataclass
from datetime import date

from lianghua.models.types import ACTIONS, Action
from lianghua.models.validation import _require_finite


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
        if self.action not in ACTIONS:
            raise ValueError("action must be one of: buy, sell, hold")

        # score 控制在 -1 到 1 之间，方便以后统一比较信号强弱。
        if not -1.0 <= self.score <= 1.0:
            raise ValueError("score must be between -1.0 and 1.0")

        # 每个信号必须有原因，避免以后无法复盘“为什么买/卖”。
        if not self.reason.strip():
            raise ValueError("reason must not be empty")
