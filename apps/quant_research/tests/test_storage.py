"""SQLite 存储层测试。

这些测试确认 storage.py 能把策略、行情、回测和交易记录保存到 SQLite。
存储层是“可追溯”的基础：以后复盘策略时，需要知道当时用了什么参数、哪些行情、产生了哪些交易。
"""

from datetime import date
from types import MappingProxyType

import pytest

from lianghua.models import Bar, StrategyDefinition, Trade
from lianghua.storage import Storage


def test_storage_initializes_schema_and_round_trips_strategy(tmp_path):
    """策略档案必须能保存再读回。

    这个测试很重要，因为策略参数和假设是回测结果的解释来源；如果读回后不一致，后续复盘就不可信。
    """
    storage = Storage(tmp_path / "nested" / "lianghua.sqlite3")
    storage.init_schema()

    strategy = StrategyDefinition(
        strategy_id="ma_cross_v1",
        name="双均线趋势策略",
        strategy_type="trend",
        version="1.0.0",
        hypothesis="短期均线上穿长期均线代表趋势增强",
        status="implemented",
        params={"short_window": 5, "long_window": 20},
    )

    storage.save_strategy(strategy)
    loaded = storage.get_strategy("ma_cross_v1")

    assert loaded == strategy
    assert storage.get_strategy("missing") is None


def test_storage_round_trips_nested_strategy_params(tmp_path):
    """嵌套策略参数保存后读回仍应保持内容一致，并且不可修改。"""
    storage = Storage(tmp_path / "lianghua.sqlite3")
    storage.init_schema()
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

    storage.save_strategy(strategy)
    loaded = storage.get_strategy("nested_params_v1")

    assert loaded == strategy
    assert isinstance(loaded.params["risk"], MappingProxyType)
    assert loaded.params["windows"] == (5, 20)
    with pytest.raises(TypeError):
        loaded.params["risk"]["max_position"] = 0.8
    with pytest.raises(TypeError):
        loaded.params["windows"][0] = 10


def test_storage_upserts_daily_bars(tmp_path):
    """同一股票同一交易日的行情应更新而不是重复插入。

    行情数据可能会因为复权或清洗规则变化而重新导入，upsert 可以保证数据库里只有最新版本。
    """
    storage = Storage(tmp_path / "lianghua.sqlite3")
    storage.init_schema()
    original_bar = Bar(
        symbol="600000",
        trade_date=date(2024, 1, 2),
        open=10.0,
        high=10.5,
        low=9.8,
        close=10.2,
        volume=100000,
        amount=1_020_000.0,
    )
    updated_bar = Bar(
        symbol="600000",
        trade_date=date(2024, 1, 2),
        open=10.1,
        high=10.8,
        low=10.0,
        close=10.6,
        volume=120000,
        amount=1_272_000.0,
        adj_factor=1.01,
        is_limit_up=True,
    )
    later_bar = Bar(
        symbol="600000",
        trade_date=date(2024, 1, 3),
        open=10.6,
        high=10.9,
        low=10.4,
        close=10.7,
        volume=90000,
        amount=963_000.0,
        is_suspended=False,
    )

    assert storage.upsert_bars([original_bar]) == 1
    assert storage.upsert_bars([updated_bar, later_bar]) == 2

    bars = storage.list_bars("600000")

    assert bars == [updated_bar, later_bar]


def test_storage_records_backtest_run_and_trades(tmp_path):
    """回测摘要和交易明细必须能按顺序保存和查询。

    回测摘要回答“结果如何”，交易明细回答“为什么得到这个结果”，两者共同支持可追溯分析。
    """
    storage = Storage(tmp_path / "lianghua.sqlite3")
    storage.init_schema()
    storage.save_backtest_run(
        run_id="run-1",
        strategy_id="ma_cross_v1",
        start_date=date(2024, 1, 1),
        end_date=date(2024, 1, 31),
        initial_cash=100_000.0,
        final_value=106_000.0,
        annual_return=0.12,
        max_drawdown=0.08,
        sharpe=1.2,
        win_rate=0.55,
        turnover=0.7,
        trade_count=2,
        risk_level="medium",
    )
    trades = [
        Trade(
            run_id="run-1",
            symbol="600000",
            trade_date=date(2024, 1, 3),
            side="buy",
            price=10.0,
            quantity=100,
            commission=0.3,
            stamp_tax=0.0,
            slippage=1.0,
            reason="短期均线上穿长期均线",
        ),
        Trade(
            run_id="run-1",
            symbol="600000",
            trade_date=date(2024, 1, 10),
            side="sell",
            price=10.8,
            quantity=100,
            commission=0.3,
            stamp_tax=1.08,
            slippage=1.0,
            reason="短期均线下穿长期均线",
        ),
    ]

    assert storage.save_trades(trades) == 2

    runs = storage.list_backtest_runs()
    loaded_trades = storage.list_trades("run-1")

    assert runs == [
        {
            "run_id": "run-1",
            "strategy_id": "ma_cross_v1",
            "start_date": date(2024, 1, 1),
            "end_date": date(2024, 1, 31),
            "initial_cash": 100_000.0,
            "final_value": 106_000.0,
            "annual_return": 0.12,
            "max_drawdown": 0.08,
            "sharpe": 1.2,
            "win_rate": 0.55,
            "turnover": 0.7,
            "trade_count": 2,
            "risk_level": "medium",
        }
    ]
    assert loaded_trades == trades


def test_storage_rejects_invalid_backtest_run_without_persisting(tmp_path):
    """存储回测摘要前必须先通过模型校验。"""
    storage = Storage(tmp_path / "lianghua.sqlite3")
    storage.init_schema()

    with pytest.raises(ValueError, match="end_date must be on or after start_date"):
        storage.save_backtest_run(
            run_id="bad-date-run",
            strategy_id="ma_cross_v1",
            start_date=date(2024, 1, 31),
            end_date=date(2024, 1, 1),
            initial_cash=100_000.0,
            final_value=101_000.0,
            annual_return=0.12,
            max_drawdown=0.08,
            sharpe=1.2,
            win_rate=0.55,
            turnover=0.7,
            trade_count=2,
            risk_level="medium",
        )

    with pytest.raises(ValueError, match="win_rate must be between 0.0 and 1.0"):
        storage.save_backtest_run(
            run_id="bad-win-rate-run",
            strategy_id="ma_cross_v1",
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
            initial_cash=100_000.0,
            final_value=101_000.0,
            annual_return=0.12,
            max_drawdown=0.08,
            sharpe=1.2,
            win_rate=1.2,
            turnover=0.7,
            trade_count=2,
            risk_level="medium",
        )

    assert storage.list_backtest_runs() == []
