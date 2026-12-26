"""
Giao diện dòng lệnh (CLI) của job ingest.
"""

import argparse
import logging
from typing import Dict, List, Optional

from .common.dates import date_range, parse_day
from .common.exceptions import AuthError, IngestionError
from .common.logging_config import setup_logging
from .config import Settings, load_settings
from .jobs.daily_report import format_report, report_day
from .jobs.ingest_orders import ingest_day

log = logging.getLogger(__name__)

MAX_DAYS = 31


def _business_day(text: str) -> str:
    """Kiểu dữ liệu cho tham số --from / --to (argparse gọi hàm này)."""
    try:
        return parse_day(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{text}' không đúng dạng YYYY-MM-DD") from None


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    """Đọc và kiểm tra tham số dòng lệnh."""
    parser = argparse.ArgumentParser(
        prog="python -m order_pipeline",
        description="Ingest đơn hàng từ Orders API vào data lake, từng ngày một.",
    )
    parser.add_argument(
        "--from",
        required=True,
        dest="start",
        type=_business_day,
        metavar="YYYY-MM-DD",
        help="Ngày bắt đầu",
    )
    parser.add_argument(
        "--to",
        dest="end",
        type=_business_day,
        metavar="YYYY-MM-DD",
        help="Ngày kết thúc (mặc định bằng --from)",
    )
    parser.add_argument(
        "--report",
        action="store_true",
        help="Tính và in báo cáo 3 chỉ số sau khi ingest",
    )
    args = parser.parse_args(argv)
    if args.end is None:
        args.end = args.start
    if args.end < args.start:
        parser.error(f"--to ({args.end}) nhỏ hơn --from ({args.start})")
    if len(date_range(args.start, args.end)) > MAX_DAYS:
        parser.error(f"khoảng ngày dài hơn {MAX_DAYS} ngày — hãy chia nhỏ")
    return args


def run(settings: Settings, days: List[str], report: bool = False) -> Dict[str, bool]:
    """Ingest lần lượt từng ngày; ngày lỗi được ghi log và bỏ qua, chạy tiếp ngày sau."""
    results = {}
    for day in days:
        try:
            ingest_day(settings, day)
            if report:
                print(format_report(report_day(settings, day), day))
            results[day] = True
        except AuthError:
            raise
        except IngestionError as e:
            log.error("Ngày %s thất bại — %s: %s", day, type(e).__name__, e)
            results[day] = False
    return results


def main(argv: Optional[List[str]] = None) -> int:
    """Điểm vào của chương trình: đọc tham số → đọc cấu hình → chạy từng ngày → tổng kết."""
    args = parse_args(argv)
    setup_logging()
    try:
        settings = load_settings()
        setup_logging(settings.log_level, settings.log_file)
        days = date_range(args.start, args.end)
        log.info("Job ingest: %s ngày (%s → %s)", len(days), args.start, args.end)
        results = run(settings, days, report=args.report)
    except IngestionError as e:
        log.error("Job dừng — %s: %s", type(e).__name__, e)
        return 1

    failed = [day for day, ok in results.items() if not ok]
    if failed:
        log.error("Job xong: %s/%s ngày thành công, lỗi: %s", len(days) - len(failed), len(days), failed)
        return 1
    log.info("Job xong: %s/%s ngày thành công", len(days), len(days))
    return 0