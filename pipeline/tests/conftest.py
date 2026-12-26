"""
Dữ liệu và đối tượng giả dùng chung cho các test.

Chạy test (đứng trong thư mục pipeline/):

    pytest                              # tất cả
    pytest tests/test_a_transforms.py   # chỉ phần A
    pytest -k A5                        # chỉ các test có "A5" trong tên
"""

import json
from pathlib import Path
from typing import List, Optional

import pytest

from order_pipeline.config import Settings

DATA_DIR = Path(__file__).resolve().parent / "data"


def load_orders(day: str) -> List[dict]:
    """Đọc các order mẫu (giống hệt dữ liệu mock API) của 1 ngày.

    Args:
        day (str): "2026-11-10" hoặc "2026-11-11".

    Returns:
        List[dict]: Các order nguyên trạng, theo thứ tự page.
    """
    with open(DATA_DIR / f"orders_{day}.jsonl", encoding="utf-8") as f:
        return [json.loads(line) for line in f]


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    """Settings dùng cho test: ghi vào thư mục tạm, retry nhanh.

    Args:
        tmp_path (Path): Thư mục tạm do pytest tạo cho mỗi test.

    Returns:
        Settings: Cấu hình với output_dir = tmp_path / "output".
    """
    return Settings(
        api_url="http://mock-api.test",
        api_key="test-key",
        timeout_seconds=1.0,
        max_retries=3,
        backoff_seconds=0.5,
        output_dir=tmp_path / "output",
        log_level="INFO",
        log_file=tmp_path / "output" / "logs" / "test.log",
    )


class FakeResponse:
    """Response giả của requests: chỉ có status_code, text và json()."""

    def __init__(self, status_code: int, body: Optional[dict] = None):
        """Tạo response giả.

        Args:
            status_code (int): HTTP status code.
            body (Optional[dict]): Body JSON; None = body không phải JSON.

        Returns:
            None
        """
        self.status_code = status_code
        self._body = body
        self.text = json.dumps(body) if body is not None else "<html>error</html>"

    def json(self) -> dict:
        """Body đã parse.

        Returns:
            dict: Body JSON.

        Raises:
            ValueError: Body không phải JSON.
        """
        if self._body is None:
            raise ValueError("not json")
        return self._body


class FakeSession:
    """Session giả: mỗi lần `get` trả response kế tiếp trong danh sách, ghi lại các lần gọi."""

    def __init__(self, responses: list):
        """Tạo session giả.

        Args:
            responses (list): Các FakeResponse (hoặc Exception để raise) theo thứ tự gọi.

        Returns:
            None
        """
        self.responses = list(responses)
        self.calls = []

    def get(self, url: str, params=None, headers=None, timeout=None):
        """Giả lập requests.Session.get.

        Args:
            url (str): URL được gọi.
            params (dict): Query string.
            headers (dict): Header.
            timeout (float): Timeout.

        Returns:
            FakeResponse: Response kế tiếp.

        Raises:
            Exception: Nếu phần tử kế tiếp là một Exception.
        """
        self.calls.append({"url": url, "params": params, "headers": headers, "timeout": timeout})
        item = self.responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    def __enter__(self):
        """Dùng được trong `with`.

        Returns:
            FakeSession: Chính nó.
        """
        return self

    def __exit__(self, *exc):
        """Thoát `with`, không làm gì.

        Returns:
            bool: False — không nuốt lỗi.
        """
        return False


def page(n: int, orders: list, has_more: bool) -> dict:
    """Tạo body của 1 page đúng cấu trúc API.

    Args:
        n (int): Số trang.
        orders (list): Các order trong trang.
        has_more (bool): Còn trang sau không.

    Returns:
        dict: Body JSON của page.
    """
    return {"page": n, "page_size": 5, "has_more": has_more, "data": {"orders": orders}}
