"""策略档案模型。"""

from dataclasses import dataclass, field
from typing import Mapping

from lianghua.models.types import STATUSES, StrategyStatus
from lianghua.models.validation import _deep_freeze


@dataclass(frozen=True)
class StrategyDefinition:
    """策略档案。

    StrategyDefinition 记录策略的基本信息，而不是策略的运行结果。
    它回答的问题是：
    - 这个策略叫什么？
    - 策略假设是什么？
    - 当前是什么版本？
    - 参数是什么？
    - 策略处于什么状态？
    """

    strategy_id: str
    name: str
    strategy_type: str
    version: str
    hypothesis: str
    status: StrategyStatus
    params: Mapping[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """校验策略档案，并冻结 params 防止创建后被改。"""
        # dataclass(frozen=True) 只能防止字段被重新赋值，不能自动防止 dict/list 内部被修改。
        # 因此这里递归冻结 params，确保策略参数留痕后不可被悄悄改掉。
        object.__setattr__(self, "params", _deep_freeze(self.params))

        if not self.strategy_id.strip():
            raise ValueError("strategy_id must not be empty")
        if not self.name.strip():
            raise ValueError("name must not be empty")
        if not self.hypothesis.strip():
            raise ValueError("hypothesis must not be empty")
        if self.status not in STATUSES:
            raise ValueError("status must be a supported strategy status")
