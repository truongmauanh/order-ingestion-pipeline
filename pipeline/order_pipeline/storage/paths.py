"""
Quy ước đường dẫn trong data lake — mọi nơi trong code đều lấy đường dẫn từ đây.

    <output_dir>/raw/orders/year=YYYY/month=MM/day=DD/orders.jsonl
    <output_dir>/reports/date=YYYY-MM-DD/report.json
"""

from pathlib import Path


def partition_path(day: str) -> str:
    """Đổi ngày thành đường dẫn partition kiểu Hive."""
    year, month, dd = day.split("-")
    return f"year={year}/month={month}/day={dd}"


def raw_orders_path(output_dir: Path, day: str) -> Path:
    """Đường dẫn file dữ liệu thô (raw) đơn hàng của 1 ngày."""
    return Path(output_dir) / "raw" / "orders" / partition_path(day) / "orders.jsonl"


def report_path(output_dir: Path, day: str) -> Path:
    """Đường dẫn file báo cáo của 1 ngày."""
    return Path(output_dir) / "reports" / f"date={day}" / "report.json"