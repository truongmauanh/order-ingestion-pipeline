"""
Custom exception của pipeline.

Cây kế thừa:

    IngestionError                 lỗi gốc của pipeline — bắt cái này là bắt được tất cả
    ├── ConfigError                thiếu / sai cấu hình (.env)
    ├── APIError                   API trả lỗi
    │   ├── AuthError              401 / 403 — sai key, retry vô ích
    │   └── TransientAPIError      timeout, mất kết nối, 429, 5xx — retry có thể thành công
    └── PayloadError               response sai cấu trúc — retry vô ích, cần người kiểm tra
"""

from typing import Optional


class IngestionError(Exception):
    """Lỗi gốc của mọi lỗi trong pipeline. Bắt `except IngestionError` ở điểm cao nhất."""


class ConfigError(IngestionError):
    """Cấu hình bị thiếu hoặc sai định dạng (ví dụ thiếu ORDERS_API_KEY). Không retry."""


class APIError(IngestionError):
    """API trả về lỗi mà pipeline không xử lý được."""

    def __init__(self, message: str, status_code: Optional[int] = None, url: Optional[str] = None):
        super().__init__(message)
        self.status_code = status_code
        self.url = url


class AuthError(APIError):
    """HTTP 401 / 403: thiếu hoặc sai API key. Không retry."""


class TransientAPIError(APIError):
    """Lỗi tạm thời: timeout, mất kết nối, HTTP 429 hoặc 5xx. Có thể retry."""


class PayloadError(IngestionError):
    """Response không đúng cấu trúc mong đợi (ví dụ thiếu data.orders). Không retry."""