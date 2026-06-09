"""代码结构规范测试。

这些测试不验证交易逻辑，而是验证代码是否符合项目约定。
当前约定：生产代码中一个文件只定义一个业务类，方便非技术读者按文件名查找概念。
"""

import ast
from pathlib import Path


SOURCE_ROOT = Path(__file__).resolve().parents[1] / "src" / "lianghua"


def test_production_files_define_at_most_one_class():
    """除 __init__.py 外，每个生产代码文件最多定义一个类。"""
    violations: list[str] = []

    for path in SOURCE_ROOT.rglob("*.py"):
        if path.name == "__init__.py":
            continue

        tree = ast.parse(path.read_text(encoding="utf-8"))
        class_names = [node.name for node in tree.body if isinstance(node, ast.ClassDef)]
        if len(class_names) > 1:
            relative_path = path.relative_to(SOURCE_ROOT)
            violations.append(f"{relative_path}: {', '.join(class_names)}")

    assert violations == []


def test_strategy_and_data_modules_use_discoverable_domain_paths():
    """常用功能应放在能通过路径快速理解的位置。"""
    assert (SOURCE_ROOT / "data" / "csv_daily_bar_importer.py").exists()
    assert (SOURCE_ROOT / "strategies" / "trend" / "moving_average_cross.py").exists()
