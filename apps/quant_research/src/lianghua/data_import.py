"""兼容旧导入路径的 CSV 日线行情导入模块。

新代码请优先使用：

    from lianghua.data import load_daily_bars_csv

保留本文件是为了让已有代码中的旧导入方式继续可用：

    from lianghua.data_import import load_daily_bars_csv
"""

from lianghua.data.csv_daily_bar_importer import REQUIRED_DAILY_BAR_COLUMNS, load_daily_bars_csv

__all__ = ["REQUIRED_DAILY_BAR_COLUMNS", "load_daily_bars_csv"]
