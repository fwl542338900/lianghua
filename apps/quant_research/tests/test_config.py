"""配置文件测试。

这些测试不是为了检查交易策略，而是为了确认项目的基础配置稳定可靠。

为什么要测试配置：
1. 版本号错误会影响后续发布和排查问题；
2. 默认资金和交易单位是回测的基础假设；
3. 默认数据库路径如果不稳定，可能导致数据写到不同目录，后续难以追踪。
"""

from pathlib import Path

from lianghua import __version__
from lianghua.config import DEFAULT_DB_PATH, DEFAULT_INITIAL_CASH, DEFAULT_LOT_SIZE


def test_package_version_is_set():
    """确认包版本号是当前第一版版本。"""
    assert __version__ == "0.1.0"


def test_default_personal_account_assumptions_are_conservative():
    """确认个人小资本场景下的默认假设。

    DEFAULT_INITIAL_CASH = 100000：只是默认示例资金，不代表实际投资建议。
    DEFAULT_LOT_SIZE = 100：A 股普通股票通常按 100 股一手交易。
    """
    assert DEFAULT_INITIAL_CASH == 100_000.0
    assert DEFAULT_LOT_SIZE == 100


def test_default_db_path_is_deterministic():
    """确认默认数据库路径固定在 app 目录下。

    这样无论用户从哪个目录运行命令，默认数据库都不会随机出现在不同地方。
    """
    expected_suffix = Path("apps") / "quant_research" / "data" / "lianghua.sqlite3"
    assert DEFAULT_DB_PATH.is_absolute()
    assert DEFAULT_DB_PATH.parts[-4:] == expected_suffix.parts
