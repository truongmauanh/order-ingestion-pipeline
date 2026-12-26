"""
Cấu hình của pipeline — đọc từ file .env / biến môi trường.
"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Union

from dotenv import load_dotenv

from ..common.exceptions import ConfigError

PROJECT_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    """Toàn bộ cấu hình của pipeline. `frozen=True`: tạo xong không sửa được."""

    api_url: str
    api_key: str = field(repr=False)
    timeout_seconds: float
    max_retries: int
    backoff_seconds: float
    output_dir: Path
    log_level: str
    log_file: Path


def _require(name: str) -> str:
    """Lấy giá trị của một biến môi trường BẮT BUỘC."""
    value = os.getenv(name, "").strip()
    if not value:
        raise ConfigError(f"Thiếu biến môi trường {name} — kiểm tra file .env")
    return value


def _number(name: str, default: str, cast: Callable[[str], Union[int, float]] = float) -> Union[int, float]:
    """Lấy biến môi trường dạng số."""
    raw = os.getenv(name, default)
    try:
        return cast(raw)
    except ValueError:
        raise ConfigError(f"{name}={raw!r} không phải số hợp lệ") from None


def _path(name: str, default: str) -> Path:
    """Lấy biến môi trường dạng đường dẫn."""
    path = Path(os.getenv(name, default))
    return path if path.is_absolute() else PROJECT_ROOT / path


def load_settings(env_file: Path = PROJECT_ROOT / ".env") -> Settings:
    """Đọc file .env (nếu có) vào biến môi trường, rồi tạo đối tượng Settings."""
    load_dotenv(env_file)
    return Settings(
        api_url=_require("ORDERS_API_URL").rstrip("/"),
        api_key=_require("ORDERS_API_KEY"),
        timeout_seconds=_number("API_TIMEOUT_SECONDS", "2"),
        max_retries=_number("API_MAX_RETRIES", "3", cast=int),
        backoff_seconds=_number("API_BACKOFF_SECONDS", "1"),
        output_dir=_path("OUTPUT_DIR", "output"),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        log_file=_path("LOG_FILE", "output/logs/ingest.log"),
    )