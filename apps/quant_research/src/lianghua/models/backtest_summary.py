"""回测摘要结果模型。"""

from dataclasses import dataclass
from datetime import date

from lianghua.models.validation import _require_finite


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
