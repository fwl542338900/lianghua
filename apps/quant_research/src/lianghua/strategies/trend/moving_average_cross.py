"""趋势类策略：双均线趋势策略。

路径说明：
- strategies/ 表示策略相关能力；
- trend/ 表示趋势类策略；
- moving_average_cross.py 表示双均线策略。

以后要找“双均线策略”，可以直接定位到本文件。
"""

from dataclasses import dataclass

from lianghua.models import Bar, Signal, StrategyDefinition


@dataclass(frozen=True)
class MovingAverageCrossStrategy:
    """双均线趋势策略。

    业务含义：
    短期均线代表近期价格方向，长期均线代表更慢的趋势背景。
    当短期均线高于长期均线时，策略认为趋势偏强；反之认为趋势偏弱。
    """

    short_window: int = 5
    long_window: int = 20
    strategy_id: str = "ma_cross_v1"

    def __post_init__(self) -> None:
        """校验均线窗口，避免生成没有业务意义的信号。"""
        if not isinstance(self.short_window, int) or isinstance(self.short_window, bool):
            raise ValueError("short_window must be an integer")
        if not isinstance(self.long_window, int) or isinstance(self.long_window, bool):
            raise ValueError("long_window must be an integer")
        if self.short_window <= 0:
            raise ValueError("short_window must be positive")
        if self.long_window <= self.short_window:
            raise ValueError("long_window must be greater than short_window")

    def definition(self) -> StrategyDefinition:
        """返回双均线策略档案。"""
        return StrategyDefinition(
            strategy_id=self.strategy_id,
            name="双均线趋势策略",
            strategy_type="trend",
            version="1.0.0",
            hypothesis="短期均线上穿长期均线代表趋势增强，适合验证低频趋势交易纪律。",
            status="implemented",
            params={"short_window": self.short_window, "long_window": self.long_window},
        )

    def generate(self, bars: list[Bar]) -> list[Signal]:
        """为每根 Bar 生成一个买入、卖出或持有信号。"""
        _validate_single_symbol_sorted_bars(bars)
        signals: list[Signal] = []
        closes = [bar.close for bar in bars]

        for index, bar in enumerate(bars):
            if index + 1 < self.long_window:
                signals.append(self._build_signal(bar, "hold", 0.0, self._insufficient_history_reason()))
                continue

            short_ma = _mean(closes[index + 1 - self.short_window : index + 1])
            long_ma = _mean(closes[index + 1 - self.long_window : index + 1])
            action, score = _action_from_moving_averages(short_ma, long_ma)
            reason = f"short_ma={short_ma:.4f}, long_ma={long_ma:.4f}"
            signals.append(self._build_signal(bar, action, score, reason))

        return signals

    def _insufficient_history_reason(self) -> str:
        """说明为什么暂时不生成买卖信号。"""
        return f"insufficient history for long_window={self.long_window}"

    def _build_signal(self, bar: Bar, action: str, score: float, reason: str) -> Signal:
        """从单根行情构造策略信号。"""
        return Signal(
            strategy_id=self.strategy_id,
            symbol=bar.symbol,
            signal_date=bar.trade_date,
            action=action,
            score=score,
            reason=reason,
        )


def _validate_single_symbol_sorted_bars(bars: list[Bar]) -> None:
    """校验行情属于单一标的，且按交易日期排序。"""
    symbols = {bar.symbol for bar in bars}
    if len(symbols) > 1:
        raise ValueError("bars must contain exactly one symbol")

    if any(current.trade_date < previous.trade_date for previous, current in zip(bars, bars[1:])):
        raise ValueError("bars must be sorted by trade_date")


def _mean(values: list[float]) -> float:
    """计算简单平均值。"""
    return sum(values) / len(values)


def _action_from_moving_averages(short_ma: float, long_ma: float) -> tuple[str, float]:
    """根据短长期均线关系决定信号动作和分数。"""
    if short_ma > long_ma:
        return "buy", 1.0
    if short_ma < long_ma:
        return "sell", -1.0
    return "hold", 0.0
