"""策略接口和双均线策略测试。

这些测试确认策略只生成可追溯的 Signal，不直接交易、不修改资金或持仓。
"""

from datetime import date
from pathlib import Path

import pytest

from lianghua.data import load_daily_bars_csv
from lianghua.models import Bar
from lianghua.strategies import StrategyRegistry
from lianghua.strategies.trend import MovingAverageCrossStrategy


SAMPLE_CSV_PATH = Path(__file__).resolve().parents[1] / "sample_data" / "daily_bars_sample.csv"


def _bar(symbol: str, trade_date: date, close: float) -> Bar:
    return Bar(
        symbol=symbol,
        trade_date=trade_date,
        open=close,
        high=close,
        low=close,
        close=close,
        volume=100,
        amount=close * 100,
    )


def test_moving_average_strategy_emits_hold_until_enough_data():
    """历史数据不足长期均线窗口时，策略只能观望。"""
    bars = load_daily_bars_csv(SAMPLE_CSV_PATH)
    strategy = MovingAverageCrossStrategy(short_window=2, long_window=4)

    signals = strategy.generate(bars)

    assert len(signals) == len(bars)
    assert [signal.action for signal in signals[:3]] == ["hold", "hold", "hold"]
    assert [signal.score for signal in signals[:3]] == [0.0, 0.0, 0.0]
    assert signals[0].reason == "insufficient history for long_window=4"


def test_moving_average_strategy_emits_buy_when_short_ma_exceeds_long_ma():
    """短期均线高于长期均线时，策略给出买入信号。"""
    bars = load_daily_bars_csv(SAMPLE_CSV_PATH)
    strategy = MovingAverageCrossStrategy(short_window=2, long_window=4)

    signals = strategy.generate(bars)

    assert signals[-1].symbol == "600000"
    assert signals[-1].signal_date == bars[-1].trade_date
    assert signals[-1].action == "buy"
    assert signals[-1].score == 1.0
    assert "short_ma=11.4500" in signals[-1].reason
    assert "long_ma=11.3250" in signals[-1].reason


def test_moving_average_strategy_definition_records_business_meaning():
    """策略档案应记录策略假设和参数，方便后续复盘。"""
    strategy = MovingAverageCrossStrategy(short_window=2, long_window=4)

    definition = strategy.definition()

    assert definition.strategy_id == "ma_cross_v1"
    assert definition.name == "双均线趋势策略"
    assert definition.strategy_type == "trend"
    assert definition.version == "1.0.0"
    assert definition.hypothesis == "短期均线上穿长期均线代表趋势增强，适合验证低频趋势交易纪律。"
    assert definition.status == "implemented"
    assert definition.params["short_window"] == 2
    assert definition.params["long_window"] == 4


def test_strategy_registry_returns_configured_strategy():
    """策略注册表应按名称创建带参数的策略实例。"""
    strategy = StrategyRegistry.create("ma_cross", {"short_window": 3, "long_window": 6})

    assert isinstance(strategy, MovingAverageCrossStrategy)
    assert strategy.short_window == 3
    assert strategy.long_window == 6


def test_strategy_registry_uses_default_windows():
    """未传参数时，双均线策略使用默认窗口。"""
    strategy = StrategyRegistry.create("ma_cross", {})

    assert isinstance(strategy, MovingAverageCrossStrategy)
    assert strategy.short_window == 5
    assert strategy.long_window == 20


def test_moving_average_strategy_rejects_mixed_symbols():
    """单次生成信号时不允许混入多个股票代码。"""
    bars = [
        _bar("600000", date(2024, 1, 1), 10.0),
        _bar("000001", date(2024, 1, 2), 11.0),
    ]
    strategy = MovingAverageCrossStrategy(short_window=1, long_window=2)

    with pytest.raises(ValueError, match="bars must contain exactly one symbol"):
        strategy.generate(bars)


def test_moving_average_strategy_rejects_unsorted_trade_dates():
    """行情必须按交易日期非递减排序，避免未来数据污染信号。"""
    bars = [
        _bar("600000", date(2024, 1, 2), 11.0),
        _bar("600000", date(2024, 1, 1), 10.0),
    ]
    strategy = MovingAverageCrossStrategy(short_window=1, long_window=2)

    with pytest.raises(ValueError, match="bars must be sorted by trade_date"):
        strategy.generate(bars)


def test_strategy_registry_accepts_integer_like_window_strings():
    """配置中的整数形式字符串可作为均线窗口。"""
    strategy = StrategyRegistry.create("ma_cross", {"short_window": "3", "long_window": "6"})

    assert isinstance(strategy, MovingAverageCrossStrategy)
    assert strategy.short_window == 3
    assert strategy.long_window == 6


def test_strategy_registry_rejects_non_integral_window_params():
    """配置窗口必须是整数形式，不能静默截断小数或布尔值。"""
    for value in (2.9, "2.9", True):
        with pytest.raises(ValueError, match="short_window must be a positive integer"):
            StrategyRegistry.create("ma_cross", {"short_window": value, "long_window": 6})


def test_strategy_registry_rejects_non_positive_window_params():
    """配置窗口必须为正整数。"""
    with pytest.raises(ValueError, match="short_window must be a positive integer"):
        StrategyRegistry.create("ma_cross", {"short_window": "0", "long_window": 6})


def test_moving_average_strategy_rejects_invalid_windows():
    """短窗口必须大于 0，长窗口必须大于短窗口。"""
    with pytest.raises(ValueError, match="short_window must be positive"):
        MovingAverageCrossStrategy(short_window=0, long_window=20)

    with pytest.raises(ValueError, match="long_window must be greater than short_window"):
        MovingAverageCrossStrategy(short_window=5, long_window=5)


def test_moving_average_strategy_rejects_non_integer_constructor_windows():
    """直接构造策略时，均线窗口必须是真正的整数。"""
    invalid_cases = [
        {"short_window": 2.9, "long_window": 6, "message": "short_window must be an integer"},
        {"short_window": True, "long_window": 6, "message": "short_window must be an integer"},
        {"short_window": 2, "long_window": False, "message": "long_window must be an integer"},
    ]

    for case in invalid_cases:
        with pytest.raises(ValueError, match=case["message"]):
            MovingAverageCrossStrategy(short_window=case["short_window"], long_window=case["long_window"])


def test_strategy_registry_rejects_unknown_strategy():
    """未知策略名称应给出明确错误。"""
    with pytest.raises(ValueError, match="unknown strategy: unknown"):
        StrategyRegistry.create("unknown", {})
