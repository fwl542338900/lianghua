"""兼容旧导入路径的双均线策略模块。

新代码请优先使用：

    from lianghua.strategies.trend import MovingAverageCrossStrategy

保留本文件是为了让已有代码中的旧导入方式继续可用：

    from lianghua.strategies.moving_average_cross import MovingAverageCrossStrategy
"""

from lianghua.strategies.trend.moving_average_cross import MovingAverageCrossStrategy

__all__ = ["MovingAverageCrossStrategy"]
