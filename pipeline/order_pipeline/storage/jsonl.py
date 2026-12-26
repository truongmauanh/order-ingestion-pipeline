"""
Đọc / ghi file theo kiểu streaming — không bao giờ load cả file vào RAM.

    write_jsonl   ghi an toàn: file tạm → xong hết mới đổi tên (không để lại file dở dang)
    read_jsonl    generator: đọc từng dòng
    write_json    ghi 1 dict ra file JSON (báo cáo)
"""

import json
import logging
from pathlib import Path
from typing import Iterable, Iterator

log = logging.getLogger(__name__)


def write_jsonl(path: Path, records: Iterable[dict]) -> int:
    """Ghi từng record ra file JSON Lines (mỗi dòng 1 JSON object), theo kiểu streaming."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(path.name + ".tmp")
    count = 0
    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            for record in records:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
                count += 1
        tmp_path.replace(path)
    finally:
        if tmp_path.exists():
            tmp_path.unlink()
            log.warning("Đã xóa file tạm %s do ghi không thành công", tmp_path.name)
    return count


def read_jsonl(path: Path) -> Iterator[dict]:
    """Generator: đọc file JSON Lines từng dòng một, bỏ qua dòng trống."""
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)


def write_json(data: dict, path: Path) -> Path:
    """Ghi 1 dict ra file JSON (thụt lề, giữ nguyên tiếng Việt), ghi đè nếu đã có."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return path