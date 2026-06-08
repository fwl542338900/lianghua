"""项目级默认配置。

这个文件只放“全局默认值”，例如默认数据库位置、默认手续费、默认初始资金等。

为什么单独放一个 config.py：
1. 避免这些数字散落在多个文件里，后续修改困难；
2. 让测试和业务代码都使用同一套默认假设；
3. 方便非技术读者快速看到系统默认采用了哪些交易假设。
"""

from pathlib import Path

# 应用名称。后续日志、命令行输出、配置文件命名都可以复用这个名称。
APP_NAME = "lianghua"

# 项目根目录：apps/quant_research。
#
# __file__ 指向当前文件：apps/quant_research/src/lianghua/config.py
# parents[0] = apps/quant_research/src/lianghua
# parents[1] = apps/quant_research/src
# parents[2] = apps/quant_research
#
# 使用绝对路径的原因：无论从仓库根目录、app 目录，还是其他目录运行命令，
# 默认数据库都固定落到 apps/quant_research/data/lianghua.sqlite3，避免路径混乱。
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# 默认 SQLite 数据库路径。
# 第一版是个人本地研究工具，因此先使用本地 SQLite，而不是外部数据库服务。
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "lianghua.sqlite3"

# 默认佣金率。
# 0.0003 表示万分之三。实际券商费率可能不同，后续可以在回测参数中覆盖。
DEFAULT_COMMISSION_RATE = 0.0003

# 默认印花税率。
# A 股印花税通常只在卖出时收取，这里只是默认值，具体规则在回测模块中使用。
DEFAULT_STAMP_TAX_RATE = 0.0005

# 默认滑点率。
# 滑点用于模拟真实交易中“看到的价格”和“实际成交价格”之间的差异。
# 加入滑点可以避免回测结果过于乐观。
DEFAULT_SLIPPAGE_RATE = 0.001

# 默认初始资金。
# 这里使用 10 万作为个人小资本账户的示例默认值，不代表实际投入建议。
DEFAULT_INITIAL_CASH = 100_000.0

# A 股普通股票一手通常是 100 股。
# 回测买卖数量必须按这个规则取整，避免出现现实中无法成交的股数。
DEFAULT_LOT_SIZE = 100
