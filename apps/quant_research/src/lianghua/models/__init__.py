"""量化研究系统的核心业务模型。

这个包定义系统里的“统一数据语言”。

为什么需要统一数据语言：
1. 行情、信号、交易、持仓、策略、回测结果是不同概念，不能混用；
2. 后续导入数据、生成策略信号、执行回测、保存记录时，都依赖这些统一对象；
3. 统一模型可以减少重复字段、减少歧义，也方便测试和复盘。

注意：
- 本包只定义数据对象和基础校验；
- 不负责读取 CSV；
- 不负责写数据库；
- 不负责执行回测；
- 不负责实盘交易。
"""

from lianghua.models.backtest_summary import BacktestSummary
from lianghua.models.bar import Bar
from lianghua.models.position import Position
from lianghua.models.signal import Signal
from lianghua.models.strategy_definition import StrategyDefinition
from lianghua.models.trade import Trade
from lianghua.models.types import Action, Side, StrategyStatus

__all__ = [
    "Action",
    "Side",
    "StrategyStatus",
    "Bar",
    "Signal",
    "Trade",
    "Position",
    "StrategyDefinition",
    "BacktestSummary",
]
