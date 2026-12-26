"""Chạy thật toàn bộ pipeline với mock API (test tự bật server trên một cổng trống).

Chỉ chạy được khi mọi TODO phần A, B đã xong. Không cần Docker.
"""

import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

from order_pipeline import cli

SERVER = Path(__file__).resolve().parents[2] / "mock_api" / "server.py"


@pytest.fixture(scope="module")
def api_url():
    """Bật mock API trên một cổng trống, tắt khi xong.

    Returns:
        str: Base URL, ví dụ "http://127.0.0.1:54321".
    """
    if not SERVER.exists():
        pytest.skip("không tìm thấy mock_api/server.py")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    proc = subprocess.Popen([sys.executable, str(SERVER), "--port", str(port)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            env={**os.environ, "MOCK_API_KEY": "e2e-key"})
    url = f"http://127.0.0.1:{port}"
    for _ in range(50):
        try:
            urllib.request.urlopen(f"{url}/health", timeout=1)
            break
        except OSError:
            time.sleep(0.1)
    yield url
    proc.terminate()
    proc.wait(timeout=5)


@pytest.fixture
def env(api_url, tmp_path, monkeypatch):
    """Biến môi trường trỏ tới mock API và thư mục output tạm.

    Returns:
        Path: Thư mục output.
    """
    out = tmp_path / "output"
    monkeypatch.setenv("ORDERS_API_URL", api_url)
    monkeypatch.setenv("ORDERS_API_KEY", "e2e-key")
    monkeypatch.setenv("OUTPUT_DIR", str(out))
    monkeypatch.setenv("LOG_FILE", str(out / "logs" / "pipeline.log"))
    return out


def test_e2e_hai_ngay_co_bao_cao(env):
    assert cli.main(["--from", "2026-11-10", "--to", "2026-11-11", "--report"]) == 0
    r10 = json.loads((env / "reports" / "date=2026-11-10" / "report.json").read_text())
    r11 = json.loads((env / "reports" / "date=2026-11-11" / "report.json").read_text())
    assert (r10["n_orders"], r10["total_revenue"], r10["n_customers"]) == (9, 2909000, 7)
    assert (r11["n_orders"], r11["total_revenue"], r11["n_customers"]) == (6, 1718000, 4)
    raw = env / "raw" / "orders" / "year=2026" / "month=11" / "day=10" / "orders.jsonl"
    assert len(raw.read_text().splitlines()) == 15


def test_e2e_ngay_doi_cau_truc_exit_1(env):
    assert cli.main(["--from", "2026-11-14"]) == 1
    day14 = env / "raw" / "orders" / "year=2026" / "month=11" / "day=14"
    assert list(day14.glob("*")) == []                        # không có file dở dang


def test_e2e_sai_key_exit_1(env, monkeypatch):
    monkeypatch.setenv("ORDERS_API_KEY", "sai-key")
    assert cli.main(["--from", "2026-11-10"]) == 1
