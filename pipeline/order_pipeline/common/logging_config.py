"""
Cấu hình logging cho cả pipeline — gọi 1 lần duy nhất ở điểm bắt đầu chương trình.

Các module khác chỉ cần:

    import logging
    log = logging.getLogger(__name__)
    log.info("...")
"""

import logging
import sys
from pathlib import Path
from typing import Optional

LOG_FORMAT = "%(asctime)s | %(levelname)-7s | %(name)-34s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def setup_logging(level: str = "INFO", log_file: Optional[Path] = None) -> None:
    """Cấu hình logging: ghi ra màn hình, và ra file nếu có `log_file`.

    Gọi lại nhiều lần (ví dụ chạy lại cell trong notebook) sẽ thay cấu hình cũ,
    không bị in lặp mỗi dòng log.

    Args:
        level (str): Mức log tối thiểu được ghi: "DEBUG", "INFO", "WARNING", "ERROR",
            "CRITICAL". Mặc định "INFO".
        log_file (Optional[Path]): File để ghi log (ghi nối vào cuối file). Thư mục
            chứa file được tự tạo nếu chưa có. None (mặc định) = chỉ ghi ra màn hình.

    Returns:
        None
    """
    handlers = [logging.StreamHandler(sys.stdout)]
    if log_file is not None:
        Path(log_file).parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(log_file, encoding="utf-8"))

    logging.basicConfig(
        level=level,
        format=LOG_FORMAT,
        datefmt=DATE_FORMAT,
        handlers=handlers,
        force=True,
    )
    logging.getLogger("urllib3").setLevel(logging.WARNING)   # bớt log của thư viện requests
