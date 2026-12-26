"""
Xử lý ngày nghiệp vụ (business date) — dạng chuỗi "YYYY-MM-DD".
"""

from datetime import date, timedelta
from typing import List


def parse_day(text: str) -> str:
    """Kiểm tra và chuẩn hóa một ngày dạng "YYYY-MM-DD"."""
    return date.fromisoformat(text).isoformat()


def date_range(start: str, end: str) -> List[str]:
    """Danh sách các ngày từ `start` đến `end`, tính cả 2 đầu."""
    first, last = date.fromisoformat(start), date.fromisoformat(end)
    if last < first:
        raise ValueError(f"ngày kết thúc {end} nhỏ hơn ngày bắt đầu {start}")
    days = (last - first).days
    return [(first + timedelta(days=i)).isoformat() for i in range(days + 1)]