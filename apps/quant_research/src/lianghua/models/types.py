"""核心业务模型使用的类型别名和运行时取值集合。"""

from typing import Literal

# 策略信号动作：买入、卖出、持有。
# Literal 的作用是让代码阅读者和类型检查工具都知道 action 只能是这三个值。
Action = Literal["buy", "sell", "hold"]

# 交易方向：买入或卖出。
Side = Literal["buy", "sell"]

# 策略生命周期状态。
# 这些状态用于记录一个策略从想法、草稿、实现、回测到模拟/实盘/停用的过程。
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

# 运行时校验用集合。
# Literal 主要帮助类型阅读；真正运行时仍然要用集合判断输入是否合法。
ACTIONS = {"buy", "sell", "hold"}
SIDES = {"buy", "sell"}
STATUSES = {
    "idea",
    "draft",
    "implemented",
    "backtested",
    "reviewed",
    "paper",
    "small_live",
    "live",
    "disabled",
}
