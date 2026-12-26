"""
Job ingest — kéo đơn hàng của 1 ngày từ API, ghi nguyên trạng (raw) ra data lake.

    API ──generator──▶ từng order ──streaming──▶ output/raw/orders/year=/month=/day=/orders.jsonl
"""

import logging
from pathlib import Path

from ..clients.orders_api import iter_orders
from ..config import Settings
from ..storage.jsonl import write_jsonl
from ..storage.paths import raw_orders_path

log = logging.getLogger(__name__)


def ingest_day(settings: Settings, day: str) -> Path:
    """Kéo toàn bộ order của 1 ngày từ API, ghi nguyên trạng ra data lake.

    Dữ liệu được stream thẳng từ API xuống file — không gom vào list.

    Args:
        settings (Settings): Cấu hình gọi API và thư mục đầu ra.
        day (str): Ngày nghiệp vụ dạng "YYYY-MM-DD".

    Returns:
        Path: Đường dẫn file JSON Lines đã ghi.

    Raises:
        IngestionError: Lỗi khi gọi API. Khi đó không có file dở dang nào được tạo.
    """
    log.info("Bắt đầu ingest ngày %s từ %s", day, settings.api_url)
    path = raw_orders_path(settings.output_dir, day)
    n = write_jsonl(path, iter_orders(settings, day))
    if n == 0:
        log.warning("Ngày %s không có order nào", day)
    log.info("Đã ghi %s order -> %s", n, path)
    return path
