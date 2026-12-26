"""Phần C — Docker: kiểm tra nhanh Dockerfile và docker-compose.yml đã điền đủ.

Test này chỉ đọc nội dung file. Kiểm tra thật: `docker compose up --build --exit-code-from pipeline`.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCKERFILE = (ROOT / "Dockerfile").read_text(encoding="utf-8")
COMPOSE = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")


def _instructions(text: str) -> str:
    """Bỏ các dòng chú thích, chỉ giữ lệnh."""
    return "\n".join(line for line in text.splitlines() if not line.strip().startswith("#"))


def test_C1_C7_dockerfile_khong_con_cho_trong():
    assert "___" not in _instructions(DOCKERFILE)


def test_C1_C7_dockerfile_noi_dung():
    text = _instructions(DOCKERFILE)
    assert re.search(r"^FROM python:3\.11-slim", text, re.M)
    assert re.search(r"^WORKDIR /app", text, re.M)
    assert re.search(r"^COPY requirements\.txt", text, re.M)
    assert re.search(r"^RUN pip install .*--no-cache-dir.*-r requirements\.txt", text, re.M)
    assert re.search(r"^COPY order_pipeline/? order_pipeline/?", text, re.M)
    assert re.search(r'^ENTRYPOINT \["python", "-m", "order_pipeline"\]', text, re.M)
    assert text.index("COPY requirements.txt") < text.index("COPY order_pipeline"), \
        "copy requirements + pip install TRƯỚC khi copy code (để tận dụng cache)"


def test_C8_C13_compose_khong_con_cho_trong():
    assert "___" not in _instructions(COMPOSE)


def test_C8_C13_compose_noi_dung():
    text = _instructions(COMPOSE)
    assert re.search(r"build:\s*\.\./mock_api", text)
    assert re.search(r'-\s*"?8000:8000"?', text)
    assert re.search(r"env_file:\s*\.env", text)
    assert re.search(r"ORDERS_API_URL:\s*http://mock-api:8000", text), "gọi service khác bằng tên service"
    assert re.search(r"-\s*\./output:/app/output", text)
    assert re.search(r"condition:\s*service_healthy", text)
