# A 股日线量化研究 MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a command-line A 股日线量化研究 MVP that imports daily bars, records strategy metadata, runs conservative backtests, calculates risk/return metrics, and stores every run for review.

**Architecture:** The project uses a small Python package under `apps/quant_research/src/lianghua/`. Core domain models, persistence, strategies, backtesting, metrics, and CLI commands are separated so future framework adapters can be added without binding strategy logic to a specific backtesting library. The first deliverable intentionally excludes automatic live trading and focuses on reliable records, conservative assumptions, and repeatable analysis.

**Tech Stack:** Python 3.11+, pandas, typer, pytest, SQLite via Python `sqlite3`, CSV for local data import.

## 非技术读者阅读说明

这份文档是“开发人员执行用计划”，所以里面会出现代码、命令和测试内容。为了方便不懂代码的人理解，可以先按下面方式阅读：

1. **先看每个 Task 的“本任务目的”**：它说明这一部分要解决什么业务问题。
2. **再看“为什么要做”**：它解释这一部分对项目价值、风险控制或后续扩展有什么意义。
3. **代码块不用逐行理解**：代码块是给开发人员复制、实现和测试用的；非技术读者只需要理解代码块上方和下方的中文解释。
4. **测试不是多余步骤**：测试的作用是提前验证系统行为是否符合预期，避免以后回测、交易记录或风险指标出现错误。
5. **Commit 是阶段留痕**：每个任务结束都提交一次，方便以后回退、审查和追踪变更。

## 本计划的核心思路

本计划不是先做一个复杂交易系统，而是先做一个可验证的个人量化研究底座：

```text
搭建项目骨架
  ↓
定义数据和交易对象
  ↓
把行情、策略、回测和交易记录保存起来
  ↓
导入样例 A 股日线数据
  ↓
实现一个简单策略
  ↓
用保守规则回测
  ↓
计算收益和风险
  ↓
通过命令行串起来
  ↓
补充使用说明和最终验证
```

这个顺序的原因是：先保证数据和记录可靠，再谈策略收益；先保证回测假设保守，再谈是否值得模拟或实盘。

## 代码规范说明

第一版开发采用以下代码规范。后续所有开发任务、子代理实现和代码审查都按这些标准执行。

### 1. 总体原则

| 原则 | 要求 |
|---|---|
| 简单优先 | 第一版只做研究、记录、回测和分析，不写实盘交易、不写复杂框架。 |
| 可读性优先 | 代码要让后续维护者容易看懂，变量名和函数名要表达业务含义。 |
| 小文件、小函数 | 每个文件只负责一类事情；函数尽量短，普通业务函数尽量 50 行以内，流程函数尽量 100 行以内，特殊复杂函数不超过 200 行。 |
| 业务含义清晰 | 交易、信号、策略、回测、风险等概念不能混用。 |
| 保守假设 | 涉及交易成本、涨跌停、停牌、仓位时，默认保守处理。 |
| 不做暗箱 | 每次信号、交易、风险判断都要能记录原因。 |

### 2. Python 代码规范

| 项目 | 规范 |
|---|---|
| Python 版本 | Python 3.11+ |
| 命名风格 | 文件、函数、变量使用 `snake_case`；类使用 `PascalCase`。 |
| 类型标注 | 主要函数、类字段必须写类型标注，例如 `list[Bar]`、`float`、`date`。 |
| 数据对象 | 优先使用 `dataclass(frozen=True)` 表示不可随意修改的业务对象。 |
| 异常处理 | 输入不合法时抛出明确 `ValueError`，错误信息要说明原因。 |
| 注释 | 不写无意义注释；对业务规则、A 股交易限制、风险假设要写清楚。 |
| 第三方依赖 | 第一版只使用必要依赖：`pandas`、`typer`、`pytest`。 |
| 数据库 | 只使用 Python 内置 `sqlite3`，避免第一版引入复杂 ORM。 |
| 复用优先 | 优先使用标准库和已有公共函数，例如 `pathlib.Path`、`datetime.date`、`json`、`sqlite3`、`dataclasses`，避免重复造轮子。 |

### 3. 测试规范

| 项目 | 规范 |
|---|---|
| 开发方式 | 采用测试驱动：先写失败测试，再写实现。 |
| 测试位置 | 所有测试放在 `apps/quant_research/tests/`。 |
| 测试命名 | 测试函数命名为 `test_具体行为`，例如 `test_bar_rejects_negative_prices`。 |
| 测试内容 | 不只测试正常情况，也测试错误输入、边界规则和 A 股限制。 |
| 测试命令 | 每个任务至少运行对应测试，关键任务运行全部测试。 |
| 通过标准 | 测试必须全部通过，不能跳过失败测试。 |

### 4. 业务建模规范

| 概念 | 规范 |
|---|---|
| 行情数据 | 用 `Bar` 表示一只股票某一天的日线数据。 |
| 策略信号 | 用 `Signal` 表示策略建议，必须包含原因。 |
| 交易记录 | 用 `Trade` 表示一笔实际模拟成交，必须记录成本和原因。 |
| 策略档案 | 用 `StrategyDefinition` 表示策略名称、假设、版本、状态和参数。 |
| 回测结果 | 用 `BacktestSummary` 或 `BacktestResult` 表示一次回测结果。 |
| 风险等级 | 用独立 `risk.py` 判断，避免和策略逻辑混在一起。 |

### 5. A 股交易规则规范

第一版必须明确体现以下保守规则：

1. 股票按 100 股一手交易；
2. 停牌日不能交易；
3. 涨停不假设可以买入；
4. 跌停不假设可以卖出；
5. 买入计算佣金和滑点；
6. 卖出计算佣金、印花税和滑点；
7. 单票仓位受限制；
8. 不能超出现金买入；
9. 每笔交易必须记录触发原因。

### 6. 文档和提交规范

| 项目 | 规范 |
|---|---|
| 文档说明 | 面向非技术读者的说明要用中文解释业务意义。 |
| Commit 粒度 | 每完成一个任务提交一次，方便追踪和回退。 |
| Commit 信息 | 使用简洁英文前缀，例如 `feat:`、`docs:`、`chore:`。 |
| 不提交内容 | 不提交本地 SQLite 数据库、真实账户、密钥、生产日志。 |

### 7. 当前代码规范结论

当前采用的是：

> **Python 3.11 + 类型标注 + dataclass 业务对象 + pytest 测试驱动 + SQLite 本地记录 + 命令行工具 + 保守 A 股交易假设。**

这套规范适合个人小资本项目起步，优点是简单、可读、可测试、可复盘；缺点是第一版不会追求高性能、大规模股票池和自动实盘能力。

## 数据来源说明

第一版的数据来源不是实时行情接口，也不是券商接口，而是：

> **用户准备好的本地 A 股日线 CSV 文件。**

也就是说，第一版系统先解决“如何记录、回测、分析和复盘”的问题，不先解决“自动联网抓取全部行情”的问题。

### 第一版为什么先用 CSV

选择 CSV 的原因：

1. **容易检查**：CSV 可以用 Excel、WPS 或文本编辑器打开，方便确认数据是否正确。
2. **降低风险**：不依赖第三方接口是否稳定、是否限流、是否收费。
3. **方便测试**：可以用一份固定样例数据反复验证系统功能。
4. **适合个人小资本项目起步**：先把研究流程跑通，再决定是否接入正式数据源。

### CSV 数据可以从哪里来

后续真实使用时，CSV 可以由用户从以下来源整理得到：

| 数据来源 | 说明 | 适合程度 |
|---|---|---|
| 券商软件导出的历史行情 | 很多券商或行情软件可以导出 K 线数据 | 适合个人起步 |
| 东方财富、同花顺、通达信等行情软件导出 | 可以人工导出日线表格，再整理为统一字段 | 适合个人起步 |
| AkShare | Python 开源数据工具，可获取部分公开行情数据 | 适合后续扩展 |
| Tushare | 常用量化数据接口，部分能力需要 token 或积分 | 适合后续扩展 |
| 聚宽、米筐等平台数据 | 数据相对完整，但通常受平台规则约束 | 适合进阶研究 |
| 自建数据服务 | 自己维护行情、财务、指数成分等数据 | 适合后期，不适合第一版 |

### 第一版样例数据

计划中会创建一份样例文件：

```text
apps/quant_research/sample_data/daily_bars_sample.csv
```

这份样例数据只用于验证流程，不代表真实投资标的建议，也不代表完整市场数据。

### 第一版 CSV 字段要求

第一版要求 CSV 至少包含这些字段：

| 字段 | 含义 |
|---|---|
| symbol | 股票代码，例如 600000 |
| trade_date | 交易日期 |
| open | 开盘价 |
| high | 最高价 |
| low | 最低价 |
| close | 收盘价 |
| volume | 成交量 |
| amount | 成交额 |
| adj_factor | 复权因子 |
| is_suspended | 是否停牌 |
| is_limit_up | 是否涨停 |
| is_limit_down | 是否跌停 |

### 后续数据源扩展方向

第一版先用 CSV。后续如果确认项目继续推进，可以再增加：

1. AkShare 自动下载；
2. Tushare 数据同步；
3. 指数成分股数据；
4. 财务因子数据；
5. 行业分类数据；
6. 数据质量校验和数据版本管理。

但这些不放在第一版，是为了避免项目一开始就被数据接口、权限、费用和稳定性问题拖住。

## 关键词解释

| 词语 | 通俗解释 |
|---|---|
| MVP | 最小可用版本，先做能跑通核心流程的版本，不追求一次做全。 |
| CLI / 命令行 | 不做网页界面，先通过终端命令运行功能，开发快、稳定、容易测试。 |
| SQLite | 一个本地小型数据库，适合个人项目记录行情、策略和回测结果。 |
| CSV | 表格文件，可以用 Excel 打开，也方便导入行情数据。 |
| 回测 | 用历史数据模拟策略过去会怎么交易、收益和亏损如何。 |
| 策略 | 一套明确的买卖规则，例如“双均线策略”。 |
| 风险等级 | 根据收益、回撤、夏普、换手率等指标给策略结果做粗略评级。 |
| 测试 | 用程序自动检查功能是否按预期工作。 |
| Commit | Git 提交，表示完成一个小阶段并保存变更记录。 |

---

## File Structure

Create a focused Python app inside `apps/quant_research/`.

```text
apps/quant_research/
  pyproject.toml
  README.md
  src/lianghua/
    __init__.py
    cli.py
    config.py
    models.py
    storage.py
    data_import.py
    strategies.py
    backtest.py
    metrics.py
    risk.py
  tests/
    test_models.py
    test_storage.py
    test_data_import.py
    test_strategies.py
    test_backtest.py
    test_metrics.py
    test_cli.py
  sample_data/
    daily_bars_sample.csv
```

Responsibilities:

- `models.py`: typed domain objects for bars, strategy definitions, signals, trades, positions, and backtest summaries.
- `storage.py`: SQLite schema creation and repository functions. This is the only file that writes to SQLite.
- `data_import.py`: CSV validation and daily bar import logic.
- `strategies.py`: framework-independent strategy protocol and first built-in strategies.
- `backtest.py`: simple conservative daily-bar backtest engine using strategy signals and A 股 constraints.
- `metrics.py`: return, drawdown, win-rate, turnover, and summary metric calculations.
- `risk.py`: strategy risk scoring and go/no-go classification.
- `cli.py`: command-line commands for initializing the database, importing bars, running backtests, and listing results.
- `config.py`: default database path, default cost assumptions, and app constants.

---

## Task 1: Python Project Scaffold

### 本任务目的

这一任务是搭建项目的“地基”。就像先建文件夹、安装工具、确定项目名称和基本配置。完成后，项目就从单纯文档阶段进入可开发、可测试的 Python 应用阶段。

### 为什么要做

如果没有这个地基，后面的行情导入、策略、回测、风险分析都没有统一放置位置，也无法通过测试确认功能是否正常。这个任务不会产生交易策略，只是让项目具备正式开发条件。

### 非技术读者重点看什么

- `pyproject.toml`：相当于项目说明书，告诉 Python 这个应用叫什么、需要哪些依赖。
- `config.py`：保存默认参数，例如初始资金、手续费、100 股一手等基础规则。
- `test_models.py`：第一批自动检查，用来确认项目能被 Python 正常识别。

### 完成后的可见结果

完成后，项目下会出现 `apps/quant_research/` 应用目录，并且可以运行第一批测试。

**Files:**
- Create: `apps/quant_research/pyproject.toml`
- Create: `apps/quant_research/README.md`
- Create: `apps/quant_research/src/lianghua/__init__.py`
- Create: `apps/quant_research/src/lianghua/config.py`
- Create: `apps/quant_research/tests/test_models.py`

- [ ] **Step 1: Create the package directories**

Run from repository root:

```powershell
if (-not (Test-Path "apps\quant_research")) { New-Item -ItemType Directory -Path "apps\quant_research" | Out-Null }
if (-not (Test-Path "apps\quant_research\src\lianghua")) { New-Item -ItemType Directory -Path "apps\quant_research\src\lianghua" -Force | Out-Null }
if (-not (Test-Path "apps\quant_research\tests")) { New-Item -ItemType Directory -Path "apps\quant_research\tests" -Force | Out-Null }
if (-not (Test-Path "apps\quant_research\sample_data")) { New-Item -ItemType Directory -Path "apps\quant_research\sample_data" -Force | Out-Null }
```

Expected: directories exist under `apps/quant_research/`.

- [ ] **Step 2: Create `pyproject.toml`**

Create `apps/quant_research/pyproject.toml`:

```toml
[project]
name = "lianghua-quant-research"
version = "0.1.0"
description = "Personal small-capital A-share daily quant research MVP"
requires-python = ">=3.11"
dependencies = []

[project.optional-dependencies]
dev = [
  "pytest>=8.0.0",
]

[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
pythonpath = ["src"]
testpaths = ["tests"]
```

- [ ] **Step 3: Create package metadata and config**

Create `apps/quant_research/src/lianghua/__init__.py`:

```python
"""Lianghua personal A-share daily quant research package."""

__version__ = "0.1.0"
```

Create `apps/quant_research/src/lianghua/config.py`:

```python
from pathlib import Path

APP_NAME = "lianghua"
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "lianghua.sqlite3"

DEFAULT_COMMISSION_RATE = 0.0003
DEFAULT_STAMP_TAX_RATE = 0.0005
DEFAULT_SLIPPAGE_RATE = 0.001
DEFAULT_INITIAL_CASH = 100_000.0
DEFAULT_LOT_SIZE = 100
```

- [ ] **Step 4: Create an initial smoke test**

Create `apps/quant_research/tests/test_models.py`:

```python
from pathlib import Path

from lianghua import __version__
from lianghua.config import DEFAULT_DB_PATH, DEFAULT_INITIAL_CASH, DEFAULT_LOT_SIZE


def test_package_version_is_set():
    assert __version__ == "0.1.0"


def test_default_personal_account_assumptions_are_conservative():
    assert DEFAULT_INITIAL_CASH == 100_000.0
    assert DEFAULT_LOT_SIZE == 100


def test_default_db_path_is_deterministic():
    expected_suffix = Path("apps") / "quant_research" / "data" / "lianghua.sqlite3"
    assert DEFAULT_DB_PATH.is_absolute()
    assert DEFAULT_DB_PATH.parts[-4:] == expected_suffix.parts
```

- [ ] **Step 5: Install package in editable mode**

Run:

```powershell
python -m pip install -e "apps\quant_research[dev]"
```

Expected: command exits with code 0 and installs `lianghua-quant-research`.

- [ ] **Step 6: Run the smoke test**

Run:

```powershell
python -m pytest apps\quant_research\tests\test_models.py -v
```

Expected: 2 tests pass.

- [ ] **Step 7: Commit scaffold**

Run:

```powershell
git add apps\quant_research
git commit -m "chore: scaffold quant research app"
```

Expected: one commit with project scaffold.

---

## Task 2: Domain Models

### 本任务目的

这一任务定义系统里最核心的“业务对象”，例如一根日线 K 线、一个买卖信号、一笔交易、一个策略定义、一次回测摘要。

### 为什么要做

量化系统最怕概念混乱。例如“信号”和“交易”混在一起，“策略收益”和“账户收益”混在一起。先定义清楚这些对象，后面记录、回测和分析才不会乱。

### 非技术读者重点看什么

- `Bar`：一条股票日线数据，包含开盘价、收盘价、成交量、是否停牌、是否涨跌停。
- `Signal`：策略给出的建议，例如买入、卖出、持有，并记录原因。
- `Trade`：真正发生的一笔模拟交易，包含价格、数量、手续费、印花税、滑点。
- `StrategyDefinition`：策略档案，记录策略名称、假设、版本、参数和状态。
- `BacktestSummary`：一次回测的摘要结果。

### 完成后的可见结果

系统开始拥有统一的数据语言。以后无论是导入行情、生成信号、保存交易，都会使用这些固定对象。

**Files:**
- Create: `apps/quant_research/src/lianghua/models.py`
- Modify: `apps/quant_research/tests/test_models.py`

- [ ] **Step 1: Replace `test_models.py` with failing domain model tests**

Replace `apps/quant_research/tests/test_models.py`:

```python
from datetime import date

import pytest

from lianghua.models import Bar, Signal, StrategyDefinition, Trade


def test_bar_rejects_negative_prices():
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


def test_signal_requires_supported_action():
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

    assert trade.gross_amount == 1000.0
    assert trade.total_cost == 1.3
    assert trade.cash_effect == -1001.3


def test_strategy_definition_tracks_hypothesis_and_status():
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
```

- [ ] **Step 2: Run tests and verify they fail**

Run:

```powershell
python -m pytest apps\quant_research\tests\test_models.py -v
```

Expected: FAIL because `lianghua.models` does not exist.

- [ ] **Step 3: Create `models.py`**

Create `apps/quant_research/src/lianghua/models.py`:

```python
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any, Literal

Action = Literal["buy", "sell", "hold"]
Side = Literal["buy", "sell"]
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


@dataclass(frozen=True)
class Bar:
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
        prices = [self.open, self.high, self.low, self.close]
        if any(price <= 0 for price in prices):
            raise ValueError("prices must be positive")
        if self.high < max(self.open, self.close, self.low):
            raise ValueError("high must be >= max(open, close, low)")
        if self.low > min(self.open, self.close, self.high):
            raise ValueError("low must be <= min(open, close, high)")
        if self.volume < 0:
            raise ValueError("volume must be non-negative")
        if self.amount < 0:
            raise ValueError("amount must be non-negative")
        if self.adj_factor <= 0:
            raise ValueError("adj_factor must be positive")


@dataclass(frozen=True)
class Signal:
    strategy_id: str
    symbol: str
    signal_date: date
    action: str
    score: float
    reason: str

    def __post_init__(self) -> None:
        if self.action not in {"buy", "sell", "hold"}:
            raise ValueError("action must be one of: buy, sell, hold")
        if not -1.0 <= self.score <= 1.0:
            raise ValueError("score must be between -1.0 and 1.0")
        if not self.reason.strip():
            raise ValueError("reason is required")


@dataclass(frozen=True)
class Trade:
    run_id: str
    symbol: str
    trade_date: date
    side: str
    price: float
    quantity: int
    commission: float
    stamp_tax: float
    slippage: float
    reason: str

    def __post_init__(self) -> None:
        if self.side not in {"buy", "sell"}:
            raise ValueError("side must be one of: buy, sell")
        if self.price <= 0:
            raise ValueError("price must be positive")
        if self.quantity <= 0:
            raise ValueError("quantity must be positive")
        if self.commission < 0 or self.stamp_tax < 0 or self.slippage < 0:
            raise ValueError("trade costs must be non-negative")
        if not self.reason.strip():
            raise ValueError("reason is required")

    @property
    def gross_amount(self) -> float:
        return self.price * self.quantity

    @property
    def total_cost(self) -> float:
        return self.commission + self.stamp_tax + self.slippage

    @property
    def cash_effect(self) -> float:
        if self.side == "buy":
            return -(self.gross_amount + self.total_cost)
        return self.gross_amount - self.total_cost


@dataclass(frozen=True)
class Position:
    symbol: str
    quantity: int
    avg_cost: float
    last_buy_date: date | None = None

    @property
    def is_empty(self) -> bool:
        return self.quantity == 0


@dataclass(frozen=True)
class StrategyDefinition:
    strategy_id: str
    name: str
    strategy_type: str
    version: str
    hypothesis: str
    status: StrategyStatus
    params: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.strategy_id.strip():
            raise ValueError("strategy_id is required")
        if not self.name.strip():
            raise ValueError("name is required")
        if not self.hypothesis.strip():
            raise ValueError("hypothesis is required")


@dataclass(frozen=True)
class BacktestSummary:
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
```

- [ ] **Step 4: Run model tests**

Run:

```powershell
python -m pytest apps\quant_research\tests\test_models.py -v
```

Expected: 5 tests pass.

- [ ] **Step 5: Commit domain models**

Run:

```powershell
git add apps\quant_research\src\lianghua\models.py apps\quant_research\tests\test_models.py
git commit -m "feat: add quant domain models"
```

Expected: one commit with model definitions and tests.

---

## Task 3: SQLite Storage and Traceability

### 本任务目的

这一任务负责把重要信息保存到本地数据库里，包括策略、行情、回测结果和交易明细。

### 为什么要做

个人量化项目如果只是在屏幕上看到一次结果，很快就会忘记当时用了什么策略、参数和数据。数据库的作用是留痕，让每次研究都能复盘。

### 非技术读者重点看什么

- `strategies` 表：保存策略档案。
- `daily_bars` 表：保存日线行情。
- `backtest_runs` 表：保存每次回测的整体结果。
- `backtest_trades` 表：保存每笔模拟交易明细。

### 完成后的可见结果

以后每次导入行情、运行回测、产生交易，都可以写入 SQLite 数据库。这样项目从“临时试验”变成“可追溯研究”。

**Files:**
- Create: `apps/quant_research/src/lianghua/storage.py`
- Create: `apps/quant_research/tests/test_storage.py`

- [ ] **Step 1: Write failing storage tests**

Create `apps/quant_research/tests/test_storage.py`:

```python
from datetime import date

from lianghua.models import Bar, StrategyDefinition, Trade
from lianghua.storage import Storage


def test_storage_initializes_schema_and_round_trips_strategy(tmp_path):
    db_path = tmp_path / "lianghua.sqlite3"
    storage = Storage(db_path)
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


def test_storage_upserts_daily_bars(tmp_path):
    db_path = tmp_path / "lianghua.sqlite3"
    storage = Storage(db_path)
    storage.init_schema()

    bar = Bar(
        symbol="600000",
        trade_date=date(2024, 1, 2),
        open=10.0,
        high=10.5,
        low=9.8,
        close=10.2,
        volume=100000,
        amount=1_020_000.0,
    )
    storage.upsert_bars([bar])
    storage.upsert_bars([bar])

    bars = storage.list_bars("600000")

    assert bars == [bar]


def test_storage_records_backtest_run_and_trades(tmp_path):
    db_path = tmp_path / "lianghua.sqlite3"
    storage = Storage(db_path)
    storage.init_schema()

    storage.save_backtest_run(
        run_id="run-1",
        strategy_id="ma_cross_v1",
        start_date=date(2024, 1, 2),
        end_date=date(2024, 1, 5),
        initial_cash=100000.0,
        final_value=101000.0,
        annual_return=0.10,
        max_drawdown=0.03,
        sharpe=1.2,
        win_rate=0.5,
        turnover=0.2,
        trade_count=1,
        risk_level="B",
    )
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
    storage.save_trades([trade])

    runs = storage.list_backtest_runs()
    trades = storage.list_trades("run-1")

    assert runs[0]["run_id"] == "run-1"
    assert runs[0]["risk_level"] == "B"
    assert trades == [trade]
```

- [ ] **Step 2: Run storage tests and verify they fail**

Run:

```powershell
python -m pytest apps\quant_research\tests\test_storage.py -v
```

Expected: FAIL because `lianghua.storage` does not exist.

- [ ] **Step 3: Create `storage.py`**

Create `apps/quant_research/src/lianghua/storage.py`:

```python
from __future__ import annotations

import json
import sqlite3
from datetime import date
from pathlib import Path
from typing import Iterable

from lianghua.models import Bar, StrategyDefinition, Trade


class Storage:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)

    def connect(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                create table if not exists strategies (
                    strategy_id text primary key,
                    name text not null,
                    strategy_type text not null,
                    version text not null,
                    hypothesis text not null,
                    status text not null,
                    params_json text not null
                );

                create table if not exists daily_bars (
                    symbol text not null,
                    trade_date text not null,
                    open real not null,
                    high real not null,
                    low real not null,
                    close real not null,
                    volume integer not null,
                    amount real not null,
                    adj_factor real not null,
                    is_suspended integer not null,
                    is_limit_up integer not null,
                    is_limit_down integer not null,
                    primary key (symbol, trade_date)
                );

                create table if not exists backtest_runs (
                    run_id text primary key,
                    strategy_id text not null,
                    start_date text not null,
                    end_date text not null,
                    initial_cash real not null,
                    final_value real not null,
                    annual_return real not null,
                    max_drawdown real not null,
                    sharpe real not null,
                    win_rate real not null,
                    turnover real not null,
                    trade_count integer not null,
                    risk_level text not null
                );

                create table if not exists backtest_trades (
                    id integer primary key autoincrement,
                    run_id text not null,
                    symbol text not null,
                    trade_date text not null,
                    side text not null,
                    price real not null,
                    quantity integer not null,
                    commission real not null,
                    stamp_tax real not null,
                    slippage real not null,
                    reason text not null
                );
                """
            )

    def save_strategy(self, strategy: StrategyDefinition) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                insert into strategies (
                    strategy_id, name, strategy_type, version, hypothesis, status, params_json
                ) values (?, ?, ?, ?, ?, ?, ?)
                on conflict(strategy_id) do update set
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
                    json.dumps(strategy.params, ensure_ascii=False, sort_keys=True),
                ),
            )

    def get_strategy(self, strategy_id: str) -> StrategyDefinition | None:
        with self.connect() as conn:
            row = conn.execute(
                "select * from strategies where strategy_id = ?",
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

    def upsert_bars(self, bars: Iterable[Bar]) -> int:
        rows = [
            (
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
            for bar in bars
        ]
        with self.connect() as conn:
            conn.executemany(
                """
                insert into daily_bars (
                    symbol, trade_date, open, high, low, close, volume, amount,
                    adj_factor, is_suspended, is_limit_up, is_limit_down
                ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                on conflict(symbol, trade_date) do update set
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
        with self.connect() as conn:
            rows = conn.execute(
                "select * from daily_bars where symbol = ? order by trade_date",
                (symbol,),
            ).fetchall()
        return [
            Bar(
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
            for row in rows
        ]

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
        with self.connect() as conn:
            conn.execute(
                """
                insert into backtest_runs (
                    run_id, strategy_id, start_date, end_date, initial_cash, final_value,
                    annual_return, max_drawdown, sharpe, win_rate, turnover, trade_count, risk_level
                ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    strategy_id,
                    start_date.isoformat(),
                    end_date.isoformat(),
                    initial_cash,
                    final_value,
                    annual_return,
                    max_drawdown,
                    sharpe,
                    win_rate,
                    turnover,
                    trade_count,
                    risk_level,
                ),
            )

    def list_backtest_runs(self) -> list[dict[str, object]]:
        with self.connect() as conn:
            rows = conn.execute(
                "select * from backtest_runs order by start_date, run_id"
            ).fetchall()
        return [dict(row) for row in rows]

    def save_trades(self, trades: Iterable[Trade]) -> int:
        rows = [
            (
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
            for trade in trades
        ]
        with self.connect() as conn:
            conn.executemany(
                """
                insert into backtest_trades (
                    run_id, symbol, trade_date, side, price, quantity,
                    commission, stamp_tax, slippage, reason
                ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )
        return len(rows)

    def list_trades(self, run_id: str) -> list[Trade]:
        with self.connect() as conn:
            rows = conn.execute(
                "select * from backtest_trades where run_id = ? order by trade_date, id",
                (run_id,),
            ).fetchall()
        return [
            Trade(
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
            for row in rows
        ]
```

- [ ] **Step 4: Run storage tests**

Run:

```powershell
python -m pytest apps\quant_research\tests\test_storage.py -v
```

Expected: 3 tests pass.

- [ ] **Step 5: Run all tests**

Run:

```powershell
python -m pytest apps\quant_research\tests -v
```

Expected: all current tests pass.

- [ ] **Step 6: Commit storage layer**

Run:

```powershell
git add apps\quant_research\src\lianghua\storage.py apps\quant_research\tests\test_storage.py
git commit -m "feat: add sqlite storage for quant records"
```

Expected: one commit with SQLite schema and repository functions.

---

## Task 4: CSV Daily Bar Import

### 本任务目的

这一任务让系统能够读取本地 CSV 行情文件，并把里面的 A 股日线数据转换成系统能理解的 `Bar` 对象。

### 为什么要做

量化研究必须先有数据。第一版先不直接接复杂数据源，而是用 CSV 文件导入，降低开发难度，也方便人工检查数据内容。

### 非技术读者重点看什么

CSV 文件可以理解成一张表格，每一行是一只股票某一天的行情。字段包括股票代码、交易日期、开盘价、最高价、最低价、收盘价、成交量、成交额，以及是否停牌、是否涨停、是否跌停。

这里的数据不是系统凭空生成的。第一版使用两类 CSV：

1. **样例 CSV**：计划中内置一份很小的样例数据，只用于测试导入、回测和记录流程是否能跑通。
2. **用户提供的真实 CSV**：正式研究时，需要用户从券商软件、行情软件、AkShare、Tushare 或其他数据源整理出符合字段要求的 CSV，再导入系统。

### 完成后的可见结果

可以把示例日线文件 `daily_bars_sample.csv` 导入系统，为后续回测提供数据。

**Files:**
- Create: `apps/quant_research/src/lianghua/data_import.py`
- Create: `apps/quant_research/tests/test_data_import.py`
- Create: `apps/quant_research/sample_data/daily_bars_sample.csv`

- [ ] **Step 1: Create sample daily bars CSV**

Create `apps/quant_research/sample_data/daily_bars_sample.csv`:

```csv
symbol,trade_date,open,high,low,close,volume,amount,adj_factor,is_suspended,is_limit_up,is_limit_down
600000,2024-01-02,10.00,10.50,9.80,10.20,100000,1020000,1.0,false,false,false
600000,2024-01-03,10.20,10.80,10.10,10.70,120000,1284000,1.0,false,false,false
600000,2024-01-04,10.70,11.20,10.60,11.10,150000,1665000,1.0,false,false,false
600000,2024-01-05,11.10,11.30,10.90,11.00,130000,1430000,1.0,false,false,false
600000,2024-01-08,11.00,11.50,10.95,11.40,160000,1824000,1.0,false,false,false
600000,2024-01-09,11.40,11.60,11.00,11.10,140000,1554000,1.0,false,false,false
600000,2024-01-10,11.10,11.90,11.00,11.80,180000,2124000,1.0,false,false,false
```

- [ ] **Step 2: Write failing import tests**

Create `apps/quant_research/tests/test_data_import.py`:

```python
from pathlib import Path

import pytest

from lianghua.data_import import load_daily_bars_csv


SAMPLE = Path(__file__).resolve().parents[1] / "sample_data" / "daily_bars_sample.csv"


def test_load_daily_bars_csv_parses_sample_file():
    bars = load_daily_bars_csv(SAMPLE)

    assert len(bars) == 7
    assert bars[0].symbol == "600000"
    assert bars[0].trade_date.isoformat() == "2024-01-02"
    assert bars[-1].close == 11.8


def test_load_daily_bars_csv_rejects_missing_required_column(tmp_path):
    bad_file = tmp_path / "bad.csv"
    bad_file.write_text(
        "symbol,trade_date,open,high,low,close,volume\n"
        "600000,2024-01-02,10,10.5,9.8,10.2,100000\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="missing required columns"):
        load_daily_bars_csv(bad_file)
```

- [ ] **Step 3: Run import tests and verify they fail**

Run:

```powershell
python -m pytest apps\quant_research\tests\test_data_import.py -v
```

Expected: FAIL because `lianghua.data_import` does not exist.

- [ ] **Step 4: Create `data_import.py`**

Create `apps/quant_research/src/lianghua/data_import.py`:

```python
from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd

from lianghua.models import Bar

REQUIRED_DAILY_BAR_COLUMNS = {
    "symbol",
    "trade_date",
    "open",
    "high",
    "low",
    "close",
    "volume",
    "amount",
    "adj_factor",
    "is_suspended",
    "is_limit_up",
    "is_limit_down",
}


def _parse_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    normalized = str(value).strip().lower()
    if normalized in {"true", "1", "yes", "y"}:
        return True
    if normalized in {"false", "0", "no", "n"}:
        return False
    raise ValueError(f"cannot parse boolean value: {value}")


def load_daily_bars_csv(path: str | Path) -> list[Bar]:
    csv_path = Path(path)
    frame = pd.read_csv(csv_path, dtype={"symbol": str})
    missing = REQUIRED_DAILY_BAR_COLUMNS - set(frame.columns)
    if missing:
        columns = ", ".join(sorted(missing))
        raise ValueError(f"missing required columns: {columns}")

    bars: list[Bar] = []
    for row in frame.to_dict(orient="records"):
        bars.append(
            Bar(
                symbol=str(row["symbol"]),
                trade_date=date.fromisoformat(str(row["trade_date"])),
                open=float(row["open"]),
                high=float(row["high"]),
                low=float(row["low"]),
                close=float(row["close"]),
                volume=int(row["volume"]),
                amount=float(row["amount"]),
                adj_factor=float(row["adj_factor"]),
                is_suspended=_parse_bool(row["is_suspended"]),
                is_limit_up=_parse_bool(row["is_limit_up"]),
                is_limit_down=_parse_bool(row["is_limit_down"]),
            )
        )
    return bars
```

- [ ] **Step 5: Run import tests**

Run:

```powershell
python -m pytest apps\quant_research\tests\test_data_import.py -v
```

Expected: 2 tests pass.

- [ ] **Step 6: Run all tests**

Run:

```powershell
python -m pytest apps\quant_research\tests -v
```

Expected: all current tests pass.

- [ ] **Step 7: Commit data import**

Run:

```powershell
git add apps\quant_research\src\lianghua\data_import.py apps\quant_research\tests\test_data_import.py apps\quant_research\sample_data\daily_bars_sample.csv
git commit -m "feat: import daily bars from csv"
```

Expected: one commit with CSV import support.

---

## Task 5: Framework-Independent Strategy Interface and Moving Average Strategy

### 本任务目的

这一任务定义策略的统一入口，并实现第一版示例策略：双均线策略。

### 为什么要做

策略不能直接写死在回测代码里，否则以后新增策略会很混乱。统一策略接口后，每个策略都按同一种方式输入行情、输出信号。这样以后可以增加动量策略、低估值策略、超跌反弹策略，而不用推翻系统。

### 非技术读者重点看什么

双均线策略的逻辑是：

```text
短期均线 > 长期均线 → 趋势偏强 → 发出买入信号
短期均线 < 长期均线 → 趋势偏弱 → 发出卖出信号
历史数据不够 → 暂时持有/不操作
```

这里的双均线策略主要用于验证系统流程，不代表它一定能实盘盈利。

### 完成后的可见结果

系统可以根据历史日线数据生成买入、卖出、持有信号，并且每个信号都有原因说明。

**Files:**
- Create: `apps/quant_research/src/lianghua/strategies.py`
- Create: `apps/quant_research/tests/test_strategies.py`

- [ ] **Step 1: Write failing strategy tests**

Create `apps/quant_research/tests/test_strategies.py`:

```python
from pathlib import Path

from lianghua.data_import import load_daily_bars_csv
from lianghua.strategies import MovingAverageCrossStrategy, StrategyRegistry


SAMPLE = Path(__file__).resolve().parents[1] / "sample_data" / "daily_bars_sample.csv"


def test_moving_average_strategy_emits_hold_until_enough_data():
    bars = load_daily_bars_csv(SAMPLE)
    strategy = MovingAverageCrossStrategy(short_window=2, long_window=4)

    signals = strategy.generate(bars[:3])

    assert [signal.action for signal in signals] == ["hold", "hold", "hold"]
    assert signals[-1].reason == "insufficient history for long_window=4"


def test_moving_average_strategy_emits_buy_when_short_ma_exceeds_long_ma():
    bars = load_daily_bars_csv(SAMPLE)
    strategy = MovingAverageCrossStrategy(short_window=2, long_window=4)

    signals = strategy.generate(bars)

    assert signals[-1].action == "buy"
    assert signals[-1].score == 1.0
    assert "short_ma" in signals[-1].reason


def test_strategy_registry_returns_configured_strategy():
    registry = StrategyRegistry()
    strategy = registry.create("ma_cross", {"short_window": 2, "long_window": 4})

    assert isinstance(strategy, MovingAverageCrossStrategy)
    assert strategy.strategy_id == "ma_cross_v1"
```

- [ ] **Step 2: Run strategy tests and verify they fail**

Run:

```powershell
python -m pytest apps\quant_research\tests\test_strategies.py -v
```

Expected: FAIL because `lianghua.strategies` does not exist.

- [ ] **Step 3: Create `strategies.py`**

Create `apps/quant_research/src/lianghua/strategies.py`:

```python
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from lianghua.models import Bar, Signal, StrategyDefinition


class Strategy(Protocol):
    strategy_id: str

    def definition(self) -> StrategyDefinition:
        raise NotImplementedError

    def generate(self, bars: list[Bar]) -> list[Signal]:
        raise NotImplementedError


@dataclass(frozen=True)
class MovingAverageCrossStrategy:
    short_window: int = 5
    long_window: int = 20
    strategy_id: str = "ma_cross_v1"

    def __post_init__(self) -> None:
        if self.short_window <= 0:
            raise ValueError("short_window must be positive")
        if self.long_window <= self.short_window:
            raise ValueError("long_window must be greater than short_window")

    def definition(self) -> StrategyDefinition:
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
        signals: list[Signal] = []
        closes = [bar.close for bar in bars]
        for index, bar in enumerate(bars):
            history_length = index + 1
            if history_length < self.long_window:
                signals.append(
                    Signal(
                        strategy_id=self.strategy_id,
                        symbol=bar.symbol,
                        signal_date=bar.trade_date,
                        action="hold",
                        score=0.0,
                        reason=f"insufficient history for long_window={self.long_window}",
                    )
                )
                continue

            short_values = closes[history_length - self.short_window : history_length]
            long_values = closes[history_length - self.long_window : history_length]
            short_ma = sum(short_values) / self.short_window
            long_ma = sum(long_values) / self.long_window

            if short_ma > long_ma:
                action = "buy"
                score = 1.0
            elif short_ma < long_ma:
                action = "sell"
                score = -1.0
            else:
                action = "hold"
                score = 0.0

            signals.append(
                Signal(
                    strategy_id=self.strategy_id,
                    symbol=bar.symbol,
                    signal_date=bar.trade_date,
                    action=action,
                    score=score,
                    reason=f"short_ma={short_ma:.4f}, long_ma={long_ma:.4f}",
                )
            )
        return signals


class StrategyRegistry:
    def create(self, name: str, params: dict[str, object]) -> Strategy:
        if name == "ma_cross":
            return MovingAverageCrossStrategy(
                short_window=int(params.get("short_window", 5)),
                long_window=int(params.get("long_window", 20)),
            )
        raise ValueError(f"unknown strategy: {name}")
```

- [ ] **Step 4: Run strategy tests**

Run:

```powershell
python -m pytest apps\quant_research\tests\test_strategies.py -v
```

Expected: 3 tests pass.

- [ ] **Step 5: Run all tests**

Run:

```powershell
python -m pytest apps\quant_research\tests -v
```

Expected: all current tests pass.

- [ ] **Step 6: Commit strategy interface**

Run:

```powershell
git add apps\quant_research\src\lianghua\strategies.py apps\quant_research\tests\test_strategies.py
git commit -m "feat: add strategy interface and moving average strategy"
```

Expected: one commit with strategy support.

---

## Task 6: Conservative Daily Backtest Engine

### 本任务目的

这一任务制作回测引擎，用历史数据模拟策略过去会如何买卖，以及最终收益和亏损如何。

### 为什么要做

回测是判断策略价值的第一道关口。但回测最容易造假或过度乐观，所以这里采用“保守回测”：宁愿低估收益，也不要高估赚钱能力。

### 非技术读者重点看什么

本任务会加入一些接近 A 股现实交易的限制：

- 股票按 100 股一手交易；
- 涨停时不假设可以买入；
- 跌停时不假设可以卖出；
- 停牌时不能交易；
- 买入和卖出都要计算成本；
- 单只股票不能超过设定仓位；
- 买入后会记录交易原因。

### 完成后的可见结果

给系统一段行情和一个策略，系统可以模拟买卖，输出交易记录和资金曲线。

**Files:**
- Create: `apps/quant_research/src/lianghua/backtest.py`
- Create: `apps/quant_research/tests/test_backtest.py`

- [ ] **Step 1: Write failing backtest tests**

Create `apps/quant_research/tests/test_backtest.py`:

```python
from pathlib import Path

from lianghua.backtest import BacktestEngine, BacktestSettings
from lianghua.data_import import load_daily_bars_csv
from lianghua.strategies import MovingAverageCrossStrategy


SAMPLE = Path(__file__).resolve().parents[1] / "sample_data" / "daily_bars_sample.csv"


def test_backtest_buys_lot_sized_position_after_signal():
    bars = load_daily_bars_csv(SAMPLE)
    strategy = MovingAverageCrossStrategy(short_window=2, long_window=4)
    engine = BacktestEngine(settings=BacktestSettings(initial_cash=100000.0, max_position_pct=0.2))

    result = engine.run("run-1", strategy, bars)

    assert result.trades
    first_buy = result.trades[0]
    assert first_buy.side == "buy"
    assert first_buy.quantity % 100 == 0
    assert first_buy.quantity > 0
    assert result.final_value > 0


def test_backtest_does_not_buy_on_limit_up_or_suspended_bar():
    bars = load_daily_bars_csv(SAMPLE)
    blocked = [
        type(bar)(
            symbol=bar.symbol,
            trade_date=bar.trade_date,
            open=bar.open,
            high=bar.high,
            low=bar.low,
            close=bar.close,
            volume=bar.volume,
            amount=bar.amount,
            adj_factor=bar.adj_factor,
            is_suspended=(index >= 3),
            is_limit_up=(index >= 3),
            is_limit_down=bar.is_limit_down,
        )
        for index, bar in enumerate(bars)
    ]
    strategy = MovingAverageCrossStrategy(short_window=2, long_window=4)
    engine = BacktestEngine(settings=BacktestSettings(initial_cash=100000.0, max_position_pct=0.2))

    result = engine.run("run-2", strategy, blocked)

    assert result.trades == []
    assert result.final_value == 100000.0
```

- [ ] **Step 2: Run backtest tests and verify they fail**

Run:

```powershell
python -m pytest apps\quant_research\tests\test_backtest.py -v
```

Expected: FAIL because `lianghua.backtest` does not exist.

- [ ] **Step 3: Create `backtest.py`**

Create `apps/quant_research/src/lianghua/backtest.py`:

```python
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from lianghua.config import (
    DEFAULT_COMMISSION_RATE,
    DEFAULT_INITIAL_CASH,
    DEFAULT_LOT_SIZE,
    DEFAULT_SLIPPAGE_RATE,
    DEFAULT_STAMP_TAX_RATE,
)
from lianghua.models import Bar, Position, Trade
from lianghua.strategies import Strategy


@dataclass(frozen=True)
class BacktestSettings:
    initial_cash: float = DEFAULT_INITIAL_CASH
    commission_rate: float = DEFAULT_COMMISSION_RATE
    stamp_tax_rate: float = DEFAULT_STAMP_TAX_RATE
    slippage_rate: float = DEFAULT_SLIPPAGE_RATE
    lot_size: int = DEFAULT_LOT_SIZE
    max_position_pct: float = 0.2


@dataclass(frozen=True)
class EquityPoint:
    trade_date: date
    total_value: float


@dataclass(frozen=True)
class BacktestResult:
    run_id: str
    strategy_id: str
    initial_cash: float
    final_value: float
    trades: list[Trade]
    equity_curve: list[EquityPoint]


class BacktestEngine:
    def __init__(self, settings: BacktestSettings | None = None) -> None:
        self.settings = settings or BacktestSettings()

    def run(self, run_id: str, strategy: Strategy, bars: list[Bar]) -> BacktestResult:
        if not bars:
            raise ValueError("bars are required")

        cash = self.settings.initial_cash
        position = Position(symbol=bars[0].symbol, quantity=0, avg_cost=0.0, last_buy_date=None)
        trades: list[Trade] = []
        equity_curve: list[EquityPoint] = []
        signals = strategy.generate(bars)

        for bar, signal in zip(bars, signals):
            if signal.action == "buy" and position.quantity == 0:
                trade = self._try_buy(run_id, bar, signal.reason, cash)
                if trade is not None:
                    cash += trade.cash_effect
                    position = Position(
                        symbol=bar.symbol,
                        quantity=trade.quantity,
                        avg_cost=trade.price,
                        last_buy_date=bar.trade_date,
                    )
                    trades.append(trade)

            elif signal.action == "sell" and position.quantity > 0:
                trade = self._try_sell(run_id, bar, signal.reason, position)
                if trade is not None:
                    cash += trade.cash_effect
                    position = Position(symbol=bar.symbol, quantity=0, avg_cost=0.0, last_buy_date=None)
                    trades.append(trade)

            total_value = cash + position.quantity * bar.close
            equity_curve.append(EquityPoint(trade_date=bar.trade_date, total_value=round(total_value, 6)))

        final_value = equity_curve[-1].total_value
        return BacktestResult(
            run_id=run_id,
            strategy_id=strategy.strategy_id,
            initial_cash=self.settings.initial_cash,
            final_value=final_value,
            trades=trades,
            equity_curve=equity_curve,
        )

    def _try_buy(self, run_id: str, bar: Bar, reason: str, cash: float) -> Trade | None:
        if bar.is_suspended or bar.is_limit_up:
            return None
        target_cash = min(cash, self.settings.initial_cash * self.settings.max_position_pct)
        raw_quantity = int(target_cash / bar.close)
        quantity = raw_quantity - (raw_quantity % self.settings.lot_size)
        if quantity <= 0:
            return None
        gross = bar.close * quantity
        commission = gross * self.settings.commission_rate
        slippage = gross * self.settings.slippage_rate
        total_needed = gross + commission + slippage
        if total_needed > cash:
            quantity -= self.settings.lot_size
            if quantity <= 0:
                return None
            gross = bar.close * quantity
            commission = gross * self.settings.commission_rate
            slippage = gross * self.settings.slippage_rate
        return Trade(
            run_id=run_id,
            symbol=bar.symbol,
            trade_date=bar.trade_date,
            side="buy",
            price=bar.close,
            quantity=quantity,
            commission=round(commission, 6),
            stamp_tax=0.0,
            slippage=round(slippage, 6),
            reason=reason,
        )

    def _try_sell(self, run_id: str, bar: Bar, reason: str, position: Position) -> Trade | None:
        if bar.is_suspended or bar.is_limit_down:
            return None
        if position.last_buy_date == bar.trade_date:
            return None
        gross = bar.close * position.quantity
        commission = gross * self.settings.commission_rate
        stamp_tax = gross * self.settings.stamp_tax_rate
        slippage = gross * self.settings.slippage_rate
        return Trade(
            run_id=run_id,
            symbol=bar.symbol,
            trade_date=bar.trade_date,
            side="sell",
            price=bar.close,
            quantity=position.quantity,
            commission=round(commission, 6),
            stamp_tax=round(stamp_tax, 6),
            slippage=round(slippage, 6),
            reason=reason,
        )
```

- [ ] **Step 4: Run backtest tests**

Run:

```powershell
python -m pytest apps\quant_research\tests\test_backtest.py -v
```

Expected: 2 tests pass.

- [ ] **Step 5: Run all tests**

Run:

```powershell
python -m pytest apps\quant_research\tests -v
```

Expected: all current tests pass.

- [ ] **Step 6: Commit backtest engine**

Run:

```powershell
git add apps\quant_research\src\lianghua\backtest.py apps\quant_research\tests\test_backtest.py
git commit -m "feat: add conservative daily backtest engine"
```

Expected: one commit with conservative backtest logic.

---

## Task 7: Metrics and Risk Classification

### 本任务目的

这一任务负责计算策略回测后的收益和风险指标，并给出一个初步风险等级。

### 为什么要做

只看最终赚了多少钱是不够的。一个策略可能赚得多，但中间回撤很大；也可能收益不高，但非常稳定。个人小资本更需要关注回撤、稳定性和交易成本。

### 非技术读者重点看什么

系统会计算：

- `total_return`：总收益率；
- `annual_return`：年化收益率；
- `max_drawdown`：最大回撤，也就是历史最高点到最低点的最大亏损幅度；
- `sharpe`：风险收益比的粗略指标；
- `turnover`：换手率，用来判断交易是否过于频繁；
- `risk_level`：风险等级。

### 完成后的可见结果

每次回测不只输出“赚了多少”，还会输出“冒了多大风险”。

**Files:**
- Create: `apps/quant_research/src/lianghua/metrics.py`
- Create: `apps/quant_research/src/lianghua/risk.py`
- Create: `apps/quant_research/tests/test_metrics.py`

- [ ] **Step 1: Write failing metrics and risk tests**

Create `apps/quant_research/tests/test_metrics.py`:

```python
from datetime import date

from lianghua.backtest import EquityPoint
from lianghua.metrics import calculate_metrics
from lianghua.risk import classify_strategy_risk


def test_calculate_metrics_returns_drawdown_and_annual_return():
    curve = [
        EquityPoint(date(2024, 1, 2), 100000.0),
        EquityPoint(date(2024, 1, 3), 102000.0),
        EquityPoint(date(2024, 1, 4), 101000.0),
        EquityPoint(date(2024, 1, 5), 104000.0),
    ]

    metrics = calculate_metrics(curve, trade_count=2, total_trade_amount=20000.0, initial_cash=100000.0)

    assert metrics["total_return"] == 0.04
    assert round(metrics["max_drawdown"], 4) == 0.0098
    assert metrics["trade_count"] == 2
    assert metrics["turnover"] == 0.2


def test_risk_classification_prefers_controlled_drawdown():
    risk = classify_strategy_risk(
        annual_return=0.12,
        max_drawdown=0.12,
        sharpe=1.1,
        turnover=0.5,
    )

    assert risk == "B"


def test_risk_classification_flags_large_drawdown():
    risk = classify_strategy_risk(
        annual_return=0.25,
        max_drawdown=0.38,
        sharpe=0.6,
        turnover=2.0,
    )

    assert risk == "D"
```

- [ ] **Step 2: Run metrics tests and verify they fail**

Run:

```powershell
python -m pytest apps\quant_research\tests\test_metrics.py -v
```

Expected: FAIL because `lianghua.metrics` and `lianghua.risk` do not exist.

- [ ] **Step 3: Create `metrics.py`**

Create `apps/quant_research/src/lianghua/metrics.py`:

```python
from __future__ import annotations

import math

from lianghua.backtest import EquityPoint


def calculate_metrics(
    equity_curve: list[EquityPoint],
    *,
    trade_count: int,
    total_trade_amount: float,
    initial_cash: float,
) -> dict[str, float | int]:
    if not equity_curve:
        raise ValueError("equity_curve is required")
    if initial_cash <= 0:
        raise ValueError("initial_cash must be positive")

    final_value = equity_curve[-1].total_value
    total_return = (final_value / initial_cash) - 1.0
    max_drawdown = _max_drawdown([point.total_value for point in equity_curve])
    daily_returns = _daily_returns([point.total_value for point in equity_curve])
    sharpe = _sharpe(daily_returns)
    annual_return = _annual_return(total_return, len(equity_curve))
    turnover = total_trade_amount / initial_cash

    return {
        "total_return": round(total_return, 6),
        "annual_return": round(annual_return, 6),
        "max_drawdown": round(max_drawdown, 6),
        "sharpe": round(sharpe, 6),
        "win_rate": 0.0,
        "turnover": round(turnover, 6),
        "trade_count": trade_count,
    }


def _max_drawdown(values: list[float]) -> float:
    peak = values[0]
    worst = 0.0
    for value in values:
        peak = max(peak, value)
        drawdown = (peak - value) / peak
        worst = max(worst, drawdown)
    return worst


def _daily_returns(values: list[float]) -> list[float]:
    returns: list[float] = []
    for previous, current in zip(values, values[1:]):
        if previous > 0:
            returns.append((current / previous) - 1.0)
    return returns


def _sharpe(returns: list[float]) -> float:
    if len(returns) < 2:
        return 0.0
    mean = sum(returns) / len(returns)
    variance = sum((value - mean) ** 2 for value in returns) / (len(returns) - 1)
    std = math.sqrt(variance)
    if std == 0:
        return 0.0
    return (mean / std) * math.sqrt(252)


def _annual_return(total_return: float, trading_days: int) -> float:
    if trading_days <= 0:
        return 0.0
    return (1.0 + total_return) ** (252 / trading_days) - 1.0
```

- [ ] **Step 4: Create `risk.py`**

Create `apps/quant_research/src/lianghua/risk.py`:

```python
from __future__ import annotations


def classify_strategy_risk(
    *,
    annual_return: float,
    max_drawdown: float,
    sharpe: float,
    turnover: float,
) -> str:
    if max_drawdown >= 0.30:
        return "D"
    if turnover > 3.0:
        return "D"
    if annual_return >= 0.10 and max_drawdown <= 0.15 and sharpe >= 1.0 and turnover <= 1.0:
        return "B"
    if annual_return >= 0.05 and max_drawdown <= 0.20:
        return "C"
    return "D"
```

- [ ] **Step 5: Run metrics tests**

Run:

```powershell
python -m pytest apps\quant_research\tests\test_metrics.py -v
```

Expected: 3 tests pass.

- [ ] **Step 6: Run all tests**

Run:

```powershell
python -m pytest apps\quant_research\tests -v
```

Expected: all current tests pass.

- [ ] **Step 7: Commit metrics and risk classification**

Run:

```powershell
git add apps\quant_research\src\lianghua\metrics.py apps\quant_research\src\lianghua\risk.py apps\quant_research\tests\test_metrics.py
git commit -m "feat: add metrics and risk classification"
```

Expected: one commit with metrics and risk scoring.

---

## Task 8: Command-Line Interface

### 本任务目的

这一任务把前面的能力串成命令行工具，让用户可以通过简单命令完成初始化、导入数据、运行回测和查看结果。

### 为什么要做

第一版不做网页界面，是为了降低复杂度。命令行虽然看起来不如页面直观，但更稳定、更容易测试，也更适合先验证核心流程。

### 非技术读者重点看什么

最终会有几个命令：

- `init-db`：创建本地数据库；
- `import-bars`：导入日线行情；
- `run-backtest`：运行一次策略回测；
- `list-runs`：查看历史回测结果。

### 完成后的可见结果

用户可以不用写代码，只通过命令运行完整流程。

**Files:**
- Create: `apps/quant_research/src/lianghua/cli.py`
- Create: `apps/quant_research/tests/test_cli.py`

- [ ] **Step 1: Write failing CLI tests**

Create `apps/quant_research/tests/test_cli.py`:

```python
from pathlib import Path

from typer.testing import CliRunner

from lianghua.cli import app


SAMPLE = Path(__file__).resolve().parents[1] / "sample_data" / "daily_bars_sample.csv"
runner = CliRunner()


def test_cli_init_db_creates_database(tmp_path):
    db_path = tmp_path / "lianghua.sqlite3"

    result = runner.invoke(app, ["init-db", "--db", str(db_path)])

    assert result.exit_code == 0
    assert db_path.exists()
    assert "initialized" in result.stdout


def test_cli_import_bars_loads_sample(tmp_path):
    db_path = tmp_path / "lianghua.sqlite3"
    runner.invoke(app, ["init-db", "--db", str(db_path)])

    result = runner.invoke(app, ["import-bars", "--db", str(db_path), "--csv", str(SAMPLE)])

    assert result.exit_code == 0
    assert "imported 7 bars" in result.stdout


def test_cli_run_backtest_records_result(tmp_path):
    db_path = tmp_path / "lianghua.sqlite3"
    runner.invoke(app, ["init-db", "--db", str(db_path)])
    runner.invoke(app, ["import-bars", "--db", str(db_path), "--csv", str(SAMPLE)])

    result = runner.invoke(
        app,
        [
            "run-backtest",
            "--db",
            str(db_path),
            "--symbol",
            "600000",
            "--strategy",
            "ma_cross",
            "--short-window",
            "2",
            "--long-window",
            "4",
        ],
    )

    assert result.exit_code == 0
    assert "run_id=" in result.stdout
    assert "risk_level=" in result.stdout
```

- [ ] **Step 2: Run CLI tests and verify they fail**

Run:

```powershell
python -m pytest apps\quant_research\tests\test_cli.py -v
```

Expected: FAIL because `lianghua.cli` does not exist.

- [ ] **Step 3: Create `cli.py`**

Create `apps/quant_research/src/lianghua/cli.py`:

```python
from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import typer

from lianghua.backtest import BacktestEngine, BacktestSettings
from lianghua.config import DEFAULT_DB_PATH
from lianghua.data_import import load_daily_bars_csv
from lianghua.metrics import calculate_metrics
from lianghua.risk import classify_strategy_risk
from lianghua.storage import Storage
from lianghua.strategies import StrategyRegistry

app = typer.Typer(help="Personal A-share daily quant research CLI")


@app.command("init-db")
def init_db(db: Path = typer.Option(DEFAULT_DB_PATH, "--db", help="SQLite database path")) -> None:
    storage = Storage(db)
    storage.init_schema()
    typer.echo(f"initialized {db}")


@app.command("import-bars")
def import_bars(
    csv: Path = typer.Option(..., "--csv", help="Daily bars CSV path"),
    db: Path = typer.Option(DEFAULT_DB_PATH, "--db", help="SQLite database path"),
) -> None:
    storage = Storage(db)
    storage.init_schema()
    bars = load_daily_bars_csv(csv)
    count = storage.upsert_bars(bars)
    typer.echo(f"imported {count} bars")


@app.command("run-backtest")
def run_backtest(
    symbol: str = typer.Option(..., "--symbol", help="A-share symbol"),
    strategy: str = typer.Option("ma_cross", "--strategy", help="Strategy name"),
    short_window: int = typer.Option(5, "--short-window", help="Short moving average window"),
    long_window: int = typer.Option(20, "--long-window", help="Long moving average window"),
    db: Path = typer.Option(DEFAULT_DB_PATH, "--db", help="SQLite database path"),
) -> None:
    storage = Storage(db)
    storage.init_schema()
    bars = storage.list_bars(symbol)
    if not bars:
        raise typer.BadParameter(f"no bars found for symbol={symbol}")

    registry = StrategyRegistry()
    strategy_instance = registry.create(
        strategy,
        {"short_window": short_window, "long_window": long_window},
    )
    storage.save_strategy(strategy_instance.definition())

    run_id = f"run-{uuid4().hex[:12]}"
    result = BacktestEngine(settings=BacktestSettings()).run(run_id, strategy_instance, bars)
    total_trade_amount = sum(trade.gross_amount for trade in result.trades)
    metrics = calculate_metrics(
        result.equity_curve,
        trade_count=len(result.trades),
        total_trade_amount=total_trade_amount,
        initial_cash=result.initial_cash,
    )
    risk_level = classify_strategy_risk(
        annual_return=float(metrics["annual_return"]),
        max_drawdown=float(metrics["max_drawdown"]),
        sharpe=float(metrics["sharpe"]),
        turnover=float(metrics["turnover"]),
    )
    storage.save_backtest_run(
        run_id=run_id,
        strategy_id=result.strategy_id,
        start_date=bars[0].trade_date,
        end_date=bars[-1].trade_date,
        initial_cash=result.initial_cash,
        final_value=result.final_value,
        annual_return=float(metrics["annual_return"]),
        max_drawdown=float(metrics["max_drawdown"]),
        sharpe=float(metrics["sharpe"]),
        win_rate=float(metrics["win_rate"]),
        turnover=float(metrics["turnover"]),
        trade_count=int(metrics["trade_count"]),
        risk_level=risk_level,
    )
    storage.save_trades(result.trades)
    typer.echo(
        f"run_id={run_id} final_value={result.final_value:.2f} "
        f"annual_return={float(metrics['annual_return']):.4f} "
        f"max_drawdown={float(metrics['max_drawdown']):.4f} "
        f"risk_level={risk_level}"
    )


@app.command("list-runs")
def list_runs(db: Path = typer.Option(DEFAULT_DB_PATH, "--db", help="SQLite database path")) -> None:
    storage = Storage(db)
    storage.init_schema()
    runs = storage.list_backtest_runs()
    if not runs:
        typer.echo("no backtest runs")
        return
    for run in runs:
        typer.echo(
            f"{run['run_id']} strategy={run['strategy_id']} "
            f"final_value={float(run['final_value']):.2f} risk_level={run['risk_level']}"
        )
```

- [ ] **Step 4: Run CLI tests**

Run:

```powershell
python -m pytest apps\quant_research\tests\test_cli.py -v
```

Expected: 3 tests pass.

- [ ] **Step 5: Run all tests**

Run:

```powershell
python -m pytest apps\quant_research\tests -v
```

Expected: all current tests pass.

- [ ] **Step 6: Manually exercise CLI with sample data**

Run:

```powershell
python -m lianghua.cli init-db --db apps\quant_research\data\lianghua.sqlite3
python -m lianghua.cli import-bars --db apps\quant_research\data\lianghua.sqlite3 --csv apps\quant_research\sample_data\daily_bars_sample.csv
python -m lianghua.cli run-backtest --db apps\quant_research\data\lianghua.sqlite3 --symbol 600000 --strategy ma_cross --short-window 2 --long-window 4
python -m lianghua.cli list-runs --db apps\quant_research\data\lianghua.sqlite3
```

Expected:

```text
initialized apps\quant_research\data\lianghua.sqlite3
imported 7 bars
run_id=run-... final_value=... annual_return=... max_drawdown=... risk_level=...
run-... strategy=ma_cross final_value=... risk_level=...
```

- [ ] **Step 7: Commit CLI**

Run:

```powershell
git add apps\quant_research\src\lianghua\cli.py apps\quant_research\tests\test_cli.py
git commit -m "feat: add quant research cli"
```

Expected: one commit with working CLI commands.

---

## Task 9: User-Facing README and Project Docs

### 本任务目的

这一任务补充面向使用者的说明文档，让非开发人员知道这个工具是什么、能做什么、不能做什么、如何运行。

### 为什么要做

量化项目如果没有说明，很容易被误解成“自动赚钱工具”。文档必须明确第一版只是研究和回测工具，不做自动实盘，也不承诺收益。

### 非技术读者重点看什么

- README：告诉用户如何安装、如何运行、有什么风险提示。
- 需求说明：确认第一版范围和验收标准。

### 完成后的可见结果

项目不仅能运行，也有清晰说明，方便以后自己复盘或交给别人继续维护。

**Files:**
- Modify: `apps/quant_research/README.md`
- Create: `docs/需求文档/A股日线量化研究MVP需求说明.md`

- [ ] **Step 1: Write app README**

Create or replace `apps/quant_research/README.md`:

```markdown
# Lianghua Quant Research

个人小资本 A 股日线量化研究 MVP。

## 定位

本应用用于研究、记录、回测和复盘 A 股日线策略。它不提供自动实盘交易能力，也不承诺策略收益。

## 当前能力

- 从 CSV 导入 A 股日线数据；
- 使用 SQLite 记录策略、行情、回测结果和交易明细；
- 运行框架无关的双均线策略；
- 使用保守 A 股日线假设进行回测；
- 计算收益、回撤、夏普、换手率等指标；
- 给策略回测结果生成风险等级；
- 通过命令行运行完整流程。

## 安装

```powershell
python -m pip install -e "apps\quant_research[dev]"
```

## 运行测试

```powershell
python -m pytest apps\quant_research\tests -v
```

## 使用示例

```powershell
python -m lianghua.cli init-db --db apps\quant_research\data\lianghua.sqlite3
python -m lianghua.cli import-bars --db apps\quant_research\data\lianghua.sqlite3 --csv apps\quant_research\sample_data\daily_bars_sample.csv
python -m lianghua.cli run-backtest --db apps\quant_research\data\lianghua.sqlite3 --symbol 600000 --strategy ma_cross --short-window 2 --long-window 4
python -m lianghua.cli list-runs --db apps\quant_research\data\lianghua.sqlite3
```

## 风险提示

本应用只用于研究和复盘。回测收益不代表未来收益。任何实盘交易都需要用户自行判断并承担风险。
```

- [ ] **Step 2: Write requirement summary document**

Create `docs/需求文档/A股日线量化研究MVP需求说明.md`:

```markdown
# A 股日线量化研究 MVP 需求说明

## 目标

建立一个个人小资本可用的 A 股日线量化研究工具，用于记录数据、验证策略、分析收益风险和减少情绪化交易。

## 第一版范围

第一版只覆盖研究和回测，不覆盖自动实盘交易。

## 核心能力

1. 导入本地 A 股日线 CSV 数据；
2. 记录策略定义、策略假设和策略参数；
3. 执行双均线策略回测；
4. 在回测中使用保守交易假设；
5. 记录回测结果和交易明细；
6. 输出收益、回撤、夏普、换手率和风险等级；
7. 支持命令行重复运行。

## 保守交易假设

- 股票按 100 股一手交易；
- 买入收取佣金和滑点；
- 卖出收取佣金、印花税和滑点；
- 涨停不假设可以买入；
- 跌停不假设可以卖出；
- 停牌日不交易；
- 单票仓位受到限制。

## 明确不做

- 不做自动实盘交易；
- 不做高频交易；
- 不做收益承诺；
- 不做代客交易；
- 不做无人工判断的自动加仓。

## 验收标准

- 测试命令 `python -m pytest apps\quant_research\tests -v` 全部通过；
- 示例 CSV 可以导入 SQLite；
- 示例双均线策略可以完成一次回测；
- 回测结果可以写入数据库；
- 命令行可以列出已记录回测。
```

- [ ] **Step 3: Run tests after docs changes**

Run:

```powershell
python -m pytest apps\quant_research\tests -v
```

Expected: all tests pass.

- [ ] **Step 4: Commit docs**

Run:

```powershell
git add apps\quant_research\README.md docs\需求文档\A股日线量化研究MVP需求说明.md
git commit -m "docs: document quant research mvp usage and scope"
```

Expected: one commit with README and requirements documentation.

---

## Task 10: Final Verification

### 本任务目的

这一任务是最终验收，确认前面所有功能真的能连起来跑通。

### 为什么要做

单个模块测试通过，不代表完整流程一定能用。最终验证要从零开始运行一遍：创建数据库、导入数据、回测、查看记录。只有完整流程跑通，第一版才算真正可用。

### 非技术读者重点看什么

最终验证报告需要明确三件事：

1. 自动测试全部通过；
2. 示例流程完整跑通；
3. 没有实现自动实盘交易。

### 完成后的可见结果

可以确认第一版达到“可研究、可回测、可记录、可复盘”的目标。

**Files:**
- No new files.

- [ ] **Step 1: Run the full test suite**

Run:

```powershell
python -m pytest apps\quant_research\tests -v
```

Expected: every test passes.

- [ ] **Step 2: Run the complete sample workflow in a clean database**

Run:

```powershell
if (Test-Path "apps\quant_research\data\lianghua.sqlite3") { Remove-Item "apps\quant_research\data\lianghua.sqlite3" -Force }
python -m lianghua.cli init-db --db apps\quant_research\data\lianghua.sqlite3
python -m lianghua.cli import-bars --db apps\quant_research\data\lianghua.sqlite3 --csv apps\quant_research\sample_data\daily_bars_sample.csv
python -m lianghua.cli run-backtest --db apps\quant_research\data\lianghua.sqlite3 --symbol 600000 --strategy ma_cross --short-window 2 --long-window 4
python -m lianghua.cli list-runs --db apps\quant_research\data\lianghua.sqlite3
```

Expected: database initializes, 7 bars import, one backtest run prints a `run_id`, and `list-runs` prints the same run.

- [ ] **Step 3: Check git status**

Run:

```powershell
git status --short
```

Expected: only the generated local SQLite file may appear as untracked if it is not ignored. Source files, tests, and docs should be committed.

- [ ] **Step 4: If the SQLite file appears as untracked, add app data ignore rule**

If `apps/quant_research/data/lianghua.sqlite3` appears in `git status --short`, append this line to `.gitignore`:

```gitignore
apps/quant_research/data/
```

Then run:

```powershell
git add .gitignore
git commit -m "chore: ignore local quant research data"
```

Expected: local SQLite data is ignored.

- [ ] **Step 5: Report final verification evidence**

Final report must include:

```text
Tests: python -m pytest apps\quant_research\tests -v passed
Sample workflow: init-db, import-bars, run-backtest, list-runs passed
Scope: research/backtest/records only; no automatic live trading implemented
```

---

## Self-Review

Spec coverage:

- Personal small-capital positioning is covered by README, requirement docs, conservative assumptions, and risk classification.
- A 股日线 scope is covered by daily bar CSV fields, A 股 lot size,涨跌停,停牌,佣金,印花税,滑点 rules.
- Research/backtest/record/analyze scope is covered by storage, strategy definitions, backtest runs, trades, metrics, risk levels, and CLI listing.
- Automatic live trading is explicitly excluded in README and requirements document.
- Framework independence is covered by strategy protocol and own storage/backtest models; no strategy depends on a third-party backtesting framework.

Consistency check:

- `StrategyRegistry.create()` returns `MovingAverageCrossStrategy`, which exposes `definition()` and `generate()` used by the CLI and backtest engine.
- `BacktestResult` fields match `metrics.calculate_metrics()` and CLI persistence.
- `Storage.save_backtest_run()` parameters match CLI values and storage tests.
- `Trade` fields match storage serialization and backtest output.

Execution note:

- Each task creates a working, testable increment.
- Each task ends with tests and a commit.
- The plan avoids live trading and keeps the project aligned with the value/risk report.
