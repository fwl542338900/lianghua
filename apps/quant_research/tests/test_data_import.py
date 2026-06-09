"""CSV 日线行情导入测试。

这些测试确认 data_import.py 能把外部 CSV 行情转换成系统统一的 Bar 对象。
"""

from datetime import date
from pathlib import Path

import pytest

from lianghua.data import load_daily_bars_csv


SAMPLE_CSV_PATH = Path(__file__).resolve().parents[1] / "sample_data" / "daily_bars_sample.csv"


def test_load_daily_bars_csv_parses_sample_file():
    """示例 CSV 应导入为 7 条日线行情。"""
    bars = load_daily_bars_csv(SAMPLE_CSV_PATH)

    assert len(bars) == 7
    assert bars[0].symbol == "600000"
    assert bars[0].trade_date == date(2024, 1, 2)
    assert bars[-1].close == 11.8


def test_load_daily_bars_csv_rejects_missing_required_column(tmp_path):
    """缺少必要字段时应给出明确错误。"""
    csv_path = tmp_path / "missing_amount.csv"
    csv_path.write_text(
        "symbol,trade_date,open,high,low,close,volume,adj_factor,is_suspended,is_limit_up,is_limit_down\n"
        "600000,2024-01-02,10.00,10.50,9.80,10.20,100000,1.0,false,false,false\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="missing required columns: amount"):
        load_daily_bars_csv(csv_path)


def test_load_daily_bars_csv_rejects_invalid_bool(tmp_path):
    """布尔字段只接受明确的真假值，避免停牌、涨跌停状态被误读。"""
    csv_path = tmp_path / "invalid_bool.csv"
    csv_path.write_text(
        "symbol,trade_date,open,high,low,close,volume,amount,adj_factor,is_suspended,is_limit_up,is_limit_down\n"
        "600000,2024-01-02,10.00,10.50,9.80,10.20,100000,1020000,1.0,maybe,false,false\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="invalid bool value"):
        load_daily_bars_csv(csv_path)


def test_load_daily_bars_csv_rejects_fractional_volume(tmp_path):
    """成交量必须是整数，避免 100.9 被悄悄截断成 100。"""
    csv_path = tmp_path / "fractional_volume.csv"
    csv_path.write_text(
        "symbol,trade_date,open,high,low,close,volume,amount,adj_factor,is_suspended,is_limit_up,is_limit_down\n"
        "600000,2024-01-02,10.00,10.50,9.80,10.20,100.9,1020000,1.0,false,false,false\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="volume must be an integer"):
        load_daily_bars_csv(csv_path)


def test_load_daily_bars_csv_rejects_missing_volume(tmp_path):
    """缺失成交量应报错，不能让空值进入行情数据。"""
    csv_path = tmp_path / "missing_volume.csv"
    csv_path.write_text(
        "symbol,trade_date,open,high,low,close,volume,amount,adj_factor,is_suspended,is_limit_up,is_limit_down\n"
        "600000,2024-01-02,10.00,10.50,9.80,10.20,,1020000,1.0,false,false,false\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="volume is required"):
        load_daily_bars_csv(csv_path)


def test_load_daily_bars_csv_rejects_missing_symbol(tmp_path):
    """缺失证券代码应报错，避免被转换成字符串 nan。"""
    csv_path = tmp_path / "missing_symbol.csv"
    csv_path.write_text(
        "symbol,trade_date,open,high,low,close,volume,amount,adj_factor,is_suspended,is_limit_up,is_limit_down\n"
        ",2024-01-02,10.00,10.50,9.80,10.20,100000,1020000,1.0,false,false,false\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="symbol is required"):
        load_daily_bars_csv(csv_path)


def test_load_daily_bars_csv_rejects_blank_symbol(tmp_path):
    """空白证券代码应报错，避免生成无法识别的行情。"""
    csv_path = tmp_path / "blank_symbol.csv"
    csv_path.write_text(
        "symbol,trade_date,open,high,low,close,volume,amount,adj_factor,is_suspended,is_limit_up,is_limit_down\n"
        "   ,2024-01-02,10.00,10.50,9.80,10.20,100000,1020000,1.0,false,false,false\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="symbol is required"):
        load_daily_bars_csv(csv_path)
