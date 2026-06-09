"""框架无关的策略接口和示例策略。

策略模块只负责把行情 Bar 转换成 Signal。
它不依赖 backtrader、vectorbt、rqalpha 等框架，也不直接交易、不修改现金或持仓。
"""

from lianghua.strategies.base import Strategy
from lianghua.strategies.moving_average_cross import MovingAverageCrossStrategy
from lianghua.strategies.registry import StrategyRegistry

__all__ = ["Strategy", "MovingAverageCrossStrategy", "StrategyRegistry"]
