"""核心业务模型测试。

这些测试用于确认“统一的数据语言”是否可靠。

本文件重点测试：
1. 行情数据是否拒绝明显错误；
2. 策略信号是否必须合法、可解释；
3. 交易记录是否正确计算金额和成本；
4. 持仓状态是否自洽；
5. 策略档案是否能记录假设和参数；
6. 回测摘要是否拒绝不合理结果。
"""

from datetime import date
from types import MappingProxyType

import pytest

from lianghua.models import Bar, BacktestSummary, Position, Signal, StrategyDefinition, Trade


def test_bar_rejects_negative_prices():
    """日线行情不允许出现负价格。

    如果价格为负，说明数据源或清洗过程出现了严重错误，不能进入后续回测。
    """
    with pytest.raises(ValueError, match="prices must be positive"):
        Bar(
            symbol="600000",
            trade_date=date(2024, 1, 2),
            open=10.0,
            high=10.5,
            low=-9.8,
            close=10.2,
            volume=100000,
            amount=1_020_000.0,
        )


def test_bar_rejects_invalid_high_low_range():
    """最高价必须覆盖开盘价、收盘价和最低价。"""
    with pytest.raises(ValueError, match="high must be >= max"):
        Bar(
            symbol="600000",
            trade_date=date(2024, 1, 2),
            open=10.0,
            high=9.9,
            low=9.8,
            close=10.2,
            volume=100000,
            amount=1_020_000.0,
        )


def test_bar_rejects_nan_price():
    """日线行情不允许出现 NaN。

    NaN 会污染收益、回撤、均线等所有计算，所以必须在模型层拒绝。
    """
    with pytest.raises(ValueError, match="numeric fields must be finite"):
        Bar(
            symbol="600000",
            trade_date=date(2024, 1, 2),
            open=float("nan"),
            high=10.5,
            low=9.8,
            close=10.2,
            volume=100000,
            amount=1_020_000.0,
        )


def test_signal_requires_supported_action():
    """策略信号只能是 buy、sell、hold。"""
    with pytest.raises(ValueError, match="action must be one of"):
        Signal(
            strategy_id="ma_cross_v1",
            symbol="600000",
            signal_date=date(2024, 1, 2),
            action="strong_buy",
            score=1.0,
            reason="unsupported action",
        )


def test_trade_amount_includes_costs():
    """交易金额要能区分毛金额、总成本和现金影响。"""
    trade = Trade(
        run_id="run-1",
        symbol="600000",
        trade_date=date(2024, 1, 3),
        side="buy",
        price=10.0,
        quantity=100,
        commission=0.3,
        stamp_tax=0.0,
        slippage=1.0,
        reason="MA5 crossed MA20",
    )

    # 毛金额 = 成交价格 * 成交数量。
    assert trade.gross_amount == 1000.0

    # 总成本 = 佣金 + 印花税 + 滑点。
    assert trade.total_cost == 1.3

    # 买入会让现金减少，所以现金影响是负数。
    assert trade.cash_effect == -1001.3


def test_position_rejects_negative_quantity():
    """持仓数量不能为负。"""
    with pytest.raises(ValueError, match="quantity must be non-negative"):
        Position(symbol="600000", quantity=-1, avg_cost=10.0)


def test_position_requires_positive_avg_cost_for_non_empty_position():
    """有持仓时，平均成本必须大于 0。"""
    with pytest.raises(ValueError, match="avg_cost must be positive"):
        Position(symbol="600000", quantity=100, avg_cost=0.0)


def test_position_requires_zero_avg_cost_for_empty_position():
    """空仓时，平均成本必须为 0。"""
    with pytest.raises(ValueError, match="avg_cost must be zero for empty positions"):
        Position(symbol="600000", quantity=0, avg_cost=10.0)


def test_strategy_definition_tracks_hypothesis_and_status():
    """策略档案必须能记录策略假设、状态和参数。"""
    strategy = StrategyDefinition(
        strategy_id="ma_cross_v1",
        name="双均线趋势策略",
        strategy_type="trend",
        version="1.0.0",
        hypothesis="短期均线上穿长期均线代表趋势增强",
        status="implemented",
        params={"short_window": 5, "long_window": 20},
    )

    assert strategy.strategy_id == "ma_cross_v1"
    assert strategy.params["short_window"] == 5


def test_strategy_definition_params_are_immutable():
    """策略参数创建后不能被偷偷修改。

    这样可以保证回测记录里的参数和当时真实使用的参数一致。
    """
    strategy = StrategyDefinition(
        strategy_id="ma_cross_v1",
        name="双均线趋势策略",
        strategy_type="trend",
        version="1.0.0",
        hypothesis="短期均线上穿长期均线代表趋势增强",
        status="implemented",
        params={"short_window": 5},
    )

    with pytest.raises(TypeError):
        strategy.params["short_window"] = 10


def test_strategy_definition_nested_params_are_immutable():
    """嵌套参数也不能被修改，避免回测参数被事后悄悄改变。"""
    strategy = StrategyDefinition(
        strategy_id="nested_params_v1",
        name="嵌套参数策略",
        strategy_type="trend",
        version="1.0.0",
        hypothesis="复杂参数也必须可追溯",
        status="implemented",
        params={
            "windows": [5, 20],
            "risk": {"max_position": 0.5, "filters": ["volume", "trend"]},
        },
    )

    assert isinstance(strategy.params["risk"], MappingProxyType)
    assert strategy.params["windows"] == (5, 20)
    assert strategy.params["risk"]["filters"] == ("volume", "trend")
    with pytest.raises(TypeError):
        strategy.params["risk"]["max_position"] = 0.8
    with pytest.raises(TypeError):
        strategy.params["windows"][0] = 10


def test_backtest_summary_rejects_end_date_before_start_date():
    """回测结束日期不能早于开始日期。"""
    with pytest.raises(ValueError, match="end_date must be on or after start_date"):
        BacktestSummary(
            run_id="run-1",
            strategy_id="ma_cross_v1",
            start_date=date(2024, 1, 31),
            end_date=date(2024, 1, 1),
            initial_cash=100_000.0,
            final_value=101_000.0,
            annual_return=0.12,
            max_drawdown=0.08,
            sharpe=1.2,
            win_rate=0.55,
            turnover=0.8,
            trade_count=10,
            risk_level="medium",
        )


def test_backtest_summary_rejects_out_of_range_win_rate():
    """胜率必须在 0 到 1 之间。"""
    with pytest.raises(ValueError, match="win_rate must be between 0.0 and 1.0"):
        BacktestSummary(
            run_id="run-1",
            strategy_id="ma_cross_v1",
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
            initial_cash=100_000.0,
            final_value=101_000.0,
            annual_return=0.12,
            max_drawdown=0.08,
            sharpe=1.2,
            win_rate=1.2,
            turnover=0.8,
            trade_count=10,
            risk_level="medium",
        )


def test_backtest_summary_rejects_negative_final_value():
    """最终资产不能为负。"""
    with pytest.raises(ValueError, match="final_value must be non-negative"):
        BacktestSummary(
            run_id="run-1",
            strategy_id="ma_cross_v1",
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
            initial_cash=100_000.0,
            final_value=-1.0,
            annual_return=0.12,
            max_drawdown=0.08,
            sharpe=1.2,
            win_rate=0.55,
            turnover=0.8,
            trade_count=10,
            risk_level="medium",
        )
