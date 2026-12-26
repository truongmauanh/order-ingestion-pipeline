"""
Job báo cáo — tính 3 chỉ số của buổi 32 từ file raw, theo kiểu streaming.

    file raw ──read_jsonl──▶ flatten + làm sạch ──▶ lọc trùng ──▶ đơn hợp lệ ──▶ 3 chỉ số ──▶ report.json
"""

import logging

from ..config import Settings
from ..storage.jsonl import read_jsonl, write_json
from ..storage.paths import raw_orders_path, report_path
from ..transforms.orders import build_report, clean_row, dedupe_latest, flatten_order, is_valid

log = logging.getLogger(__name__)


def report_day(settings: Settings, day: str) -> dict:
    """Tính 3 chỉ số của 1 ngày từ file raw và ghi ra <output_dir>/reports/date=<day>/report.json."""
    raw = raw_orders_path(settings.output_dir, day)
    rows = (clean_row(flatten_order(order)) for order in read_jsonl(raw))
    unique_rows = dedupe_latest(rows)
    valid_rows = (row for row in unique_rows if is_valid(row))
    report = build_report(valid_rows)
    path = write_json({"day": day, **report}, report_path(settings.output_dir, day))
    log.info("Báo cáo: %s đơn hợp lệ / %s đơn duy nhất -> %s", report["n_orders"], len(unique_rows), path)
    return report


def format_report(report: dict, day: str) -> str:
    """Định dạng báo cáo thành đoạn văn bản nhiều dòng để in ra màn hình."""
    lines = [f"BÁO CÁO NGÀY {day}",
             f"  Số đơn thành công : {report['n_orders']:,}",
             f"  Số khách hàng     : {report['n_customers']:,}",
             "  Doanh thu theo thành phố:"]
    for city, amount in sorted(report["revenue_by_city"].items(), key=lambda kv: -kv[1]):
        lines.append(f"    {city:<12} {amount:>15,}")
    lines.append(f"    {'TỔNG':<12} {report['total_revenue']:>15,}")
    return "\n".join(lines)