"""框架无关的策略接口。"""

from typing import Protocol

from lianghua.models import Bar, Signal, StrategyDefinition


class Strategy(Protocol):
    """策略接口。

    每个策略都应能说明自己的业务定义，并根据行情生成可追溯信号。
    """

    strategy_id: str

    def definition(self) -> StrategyDefinition:
        """返回策略档案，用于记录策略假设和参数。"""

    def generate(self, bars: list[Bar]) -> list[Signal]:
        """根据日线行情生成一组策略信号。"""
