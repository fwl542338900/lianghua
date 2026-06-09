"""SQLite 本地存储层。

本文件集中处理数据库读写，其他模块不直接操作 SQLite。
这样做可以让策略、行情、回测和交易记录都有统一入口，方便以后追踪“数据从哪里来、结果如何产生”。
"""

from __future__ import annotations

import json
import sqlite3
from datetime import date
from pathlib import Path

from lianghua.models import Bar, BacktestSummary, StrategyDefinition, Trade


class Storage:
    """量化研究系统的 SQLite 存储入口。

    Storage 只负责保存和读取记录，不负责导入数据、执行回测或生成交易。
    """

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)

    def connect(self) -> sqlite3.Connection:
        """创建数据库连接，并确保数据库文件所在目录存在。"""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def init_schema(self) -> None:
        """初始化第一版需要的全部表。

        使用 IF NOT EXISTS 是为了让初始化命令可以安全重复执行，不会覆盖已有研究记录。
        """
        with self.connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS strategies (
                    strategy_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    strategy_type TEXT NOT NULL,
                    version TEXT NOT NULL,
                    hypothesis TEXT NOT NULL,
                    status TEXT NOT NULL,
                    params_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS daily_bars (
                    symbol TEXT NOT NULL,
                    trade_date TEXT NOT NULL,
                    open REAL NOT NULL,
                    high REAL NOT NULL,
                    low REAL NOT NULL,
                    close REAL NOT NULL,
                    volume INTEGER NOT NULL,
                    amount REAL NOT NULL,
                    adj_factor REAL NOT NULL,
                    is_suspended INTEGER NOT NULL,
                    is_limit_up INTEGER NOT NULL,
                    is_limit_down INTEGER NOT NULL,
                    PRIMARY KEY (symbol, trade_date)
                );

                CREATE TABLE IF NOT EXISTS backtest_runs (
                    run_id TEXT PRIMARY KEY,
                    strategy_id TEXT NOT NULL,
                    start_date TEXT NOT NULL,
                    end_date TEXT NOT NULL,
                    initial_cash REAL NOT NULL,
                    final_value REAL NOT NULL,
                    annual_return REAL NOT NULL,
                    max_drawdown REAL NOT NULL,
                    sharpe REAL NOT NULL,
                    win_rate REAL NOT NULL,
                    turnover REAL NOT NULL,
                    trade_count INTEGER NOT NULL,
                    risk_level TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS backtest_trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    trade_date TEXT NOT NULL,
                    side TEXT NOT NULL,
                    price REAL NOT NULL,
                    quantity INTEGER NOT NULL,
                    commission REAL NOT NULL,
                    stamp_tax REAL NOT NULL,
                    slippage REAL NOT NULL,
                    reason TEXT NOT NULL
                );
                """
            )

    def save_strategy(self, strategy: StrategyDefinition) -> None:
        """新增或更新策略档案。"""
        params_json = json.dumps(_to_json_compatible(strategy.params), ensure_ascii=False, sort_keys=True)
        with self.connect() as connection:
            connection.execute(
                """
                INSERT INTO strategies (
                    strategy_id, name, strategy_type, version, hypothesis, status, params_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(strategy_id) DO UPDATE SET
                    name = excluded.name,
                    strategy_type = excluded.strategy_type,
                    version = excluded.version,
                    hypothesis = excluded.hypothesis,
                    status = excluded.status,
                    params_json = excluded.params_json
                """,
                (
                    strategy.strategy_id,
                    strategy.name,
                    strategy.strategy_type,
                    strategy.version,
                    strategy.hypothesis,
                    strategy.status,
                    params_json,
                ),
            )

    def get_strategy(self, strategy_id: str) -> StrategyDefinition | None:
        """按策略编号读取策略档案，找不到时返回 None。"""
        with self.connect() as connection:
            row = connection.execute(
                """
                SELECT strategy_id, name, strategy_type, version, hypothesis, status, params_json
                FROM strategies
                WHERE strategy_id = ?
                """,
                (strategy_id,),
            ).fetchone()

        if row is None:
            return None
        return StrategyDefinition(
            strategy_id=row["strategy_id"],
            name=row["name"],
            strategy_type=row["strategy_type"],
            version=row["version"],
            hypothesis=row["hypothesis"],
            status=row["status"],
            params=json.loads(row["params_json"]),
        )

    def upsert_bars(self, bars: list[Bar]) -> int:
        """批量新增或更新日线行情，返回处理的记录数。"""
        rows = [_bar_to_row(bar) for bar in bars]
        with self.connect() as connection:
            connection.executemany(
                """
                INSERT INTO daily_bars (
                    symbol, trade_date, open, high, low, close, volume, amount,
                    adj_factor, is_suspended, is_limit_up, is_limit_down
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(symbol, trade_date) DO UPDATE SET
                    open = excluded.open,
                    high = excluded.high,
                    low = excluded.low,
                    close = excluded.close,
                    volume = excluded.volume,
                    amount = excluded.amount,
                    adj_factor = excluded.adj_factor,
                    is_suspended = excluded.is_suspended,
                    is_limit_up = excluded.is_limit_up,
                    is_limit_down = excluded.is_limit_down
                """,
                rows,
            )
        return len(rows)

    def list_bars(self, symbol: str) -> list[Bar]:
        """按交易日顺序读取某只股票的日线行情。"""
        with self.connect() as connection:
            rows = connection.execute(
                """
                SELECT symbol, trade_date, open, high, low, close, volume, amount,
                       adj_factor, is_suspended, is_limit_up, is_limit_down
                FROM daily_bars
                WHERE symbol = ?
                ORDER BY trade_date
                """,
                (symbol,),
            ).fetchall()
        return [_row_to_bar(row) for row in rows]

    def save_backtest_run(
        self,
        *,
        run_id: str,
        strategy_id: str,
        start_date: date,
        end_date: date,
        initial_cash: float,
        final_value: float,
        annual_return: float,
        max_drawdown: float,
        sharpe: float,
        win_rate: float,
        turnover: float,
        trade_count: int,
        risk_level: str,
    ) -> None:
        """保存一次回测摘要结果。"""
        # 先构造 BacktestSummary，让模型层统一校验日期、胜率等业务规则。
        summary = BacktestSummary(
            run_id=run_id,
            strategy_id=strategy_id,
            start_date=start_date,
            end_date=end_date,
            initial_cash=initial_cash,
            final_value=final_value,
            annual_return=annual_return,
            max_drawdown=max_drawdown,
            sharpe=sharpe,
            win_rate=win_rate,
            turnover=turnover,
            trade_count=trade_count,
            risk_level=risk_level,
        )
        with self.connect() as connection:
            connection.execute(
                """
                INSERT INTO backtest_runs (
                    run_id, strategy_id, start_date, end_date, initial_cash, final_value,
                    annual_return, max_drawdown, sharpe, win_rate, turnover, trade_count, risk_level
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    summary.run_id,
                    summary.strategy_id,
                    summary.start_date.isoformat(),
                    summary.end_date.isoformat(),
                    summary.initial_cash,
                    summary.final_value,
                    summary.annual_return,
                    summary.max_drawdown,
                    summary.sharpe,
                    summary.win_rate,
                    summary.turnover,
                    summary.trade_count,
                    summary.risk_level,
                ),
            )

    def list_backtest_runs(self) -> list[dict[str, object]]:
        """按开始日期和回测编号读取回测摘要列表。"""
        with self.connect() as connection:
            rows = connection.execute(
                """
                SELECT run_id, strategy_id, start_date, end_date, initial_cash, final_value,
                       annual_return, max_drawdown, sharpe, win_rate, turnover, trade_count, risk_level
                FROM backtest_runs
                ORDER BY start_date, run_id
                """
            ).fetchall()
        return [_row_to_backtest_run(row) for row in rows]

    def save_trades(self, trades: list[Trade]) -> int:
        """批量保存交易明细，返回插入的交易数量。"""
        rows = [_trade_to_row(trade) for trade in trades]
        with self.connect() as connection:
            connection.executemany(
                """
                INSERT INTO backtest_trades (
                    run_id, symbol, trade_date, side, price, quantity,
                    commission, stamp_tax, slippage, reason
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )
        return len(rows)

    def list_trades(self, run_id: str) -> list[Trade]:
        """按交易日期和插入顺序读取某次回测的交易明细。"""
        with self.connect() as connection:
            rows = connection.execute(
                """
                SELECT run_id, symbol, trade_date, side, price, quantity,
                       commission, stamp_tax, slippage, reason
                FROM backtest_trades
                WHERE run_id = ?
                ORDER BY trade_date, id
                """,
                (run_id,),
            ).fetchall()
        return [_row_to_trade(row) for row in rows]


def _to_json_compatible(value: object) -> object:
    """把只读参数还原为 JSON 能保存的 dict/list 基础结构。"""
    if isinstance(value, dict):
        return {key: _to_json_compatible(item) for key, item in value.items()}
    if hasattr(value, "items"):
        return {key: _to_json_compatible(item) for key, item in value.items()}
    if isinstance(value, tuple | list):
        return [_to_json_compatible(item) for item in value]
    return value


def _bar_to_row(bar: Bar) -> tuple[object, ...]:
    """把 Bar 转成 SQLite 可保存的基础类型。"""
    return (
        bar.symbol,
        bar.trade_date.isoformat(),
        bar.open,
        bar.high,
        bar.low,
        bar.close,
        bar.volume,
        bar.amount,
        bar.adj_factor,
        int(bar.is_suspended),
        int(bar.is_limit_up),
        int(bar.is_limit_down),
    )


def _row_to_bar(row: sqlite3.Row) -> Bar:
    """把数据库行还原成 Bar。"""
    return Bar(
        symbol=row["symbol"],
        trade_date=date.fromisoformat(row["trade_date"]),
        open=row["open"],
        high=row["high"],
        low=row["low"],
        close=row["close"],
        volume=row["volume"],
        amount=row["amount"],
        adj_factor=row["adj_factor"],
        is_suspended=bool(row["is_suspended"]),
        is_limit_up=bool(row["is_limit_up"]),
        is_limit_down=bool(row["is_limit_down"]),
    )


def _row_to_backtest_run(row: sqlite3.Row) -> dict[str, object]:
    """把数据库中的回测摘要行还原成业务层使用的基础类型。"""
    result = dict(row)
    result["start_date"] = date.fromisoformat(row["start_date"])
    result["end_date"] = date.fromisoformat(row["end_date"])
    return result


def _trade_to_row(trade: Trade) -> tuple[object, ...]:
    """把 Trade 转成 SQLite 可保存的基础类型。"""
    return (
        trade.run_id,
        trade.symbol,
        trade.trade_date.isoformat(),
        trade.side,
        trade.price,
        trade.quantity,
        trade.commission,
        trade.stamp_tax,
        trade.slippage,
        trade.reason,
    )


def _row_to_trade(row: sqlite3.Row) -> Trade:
    """把数据库行还原成 Trade。"""
    return Trade(
        run_id=row["run_id"],
        symbol=row["symbol"],
        trade_date=date.fromisoformat(row["trade_date"]),
        side=row["side"],
        price=row["price"],
        quantity=row["quantity"],
        commission=row["commission"],
        stamp_tax=row["stamp_tax"],
        slippage=row["slippage"],
        reason=row["reason"],
    )
