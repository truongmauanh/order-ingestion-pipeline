"""Cấu hình của pipeline — đọc từ file .env / biến môi trường.

    settings.py    Settings (dataclass), load_settings()
"""

from .settings import PROJECT_ROOT, Settings, load_settings

__all__ = ["PROJECT_ROOT", "Settings", "load_settings"]
