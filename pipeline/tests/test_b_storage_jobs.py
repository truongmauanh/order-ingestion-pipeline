"""Phần B — Buổi 33: ghi / đọc file (B7, B8), nối các bước bằng generator (B11)."""

import json
import types

import pytest

from conftest import load_orders
from order_pipeline.common.exceptions import TransientAPIError
from order_pipeline.jobs.daily_report import report_day
from order_pipeline.storage.jsonl import read_jsonl, write_jsonl
from order_pipeline.storage.paths import raw_orders_path


def test_B7_write_jsonl(tmp_path):
    path = tmp_path / "a" / "b" / "data.jsonl"
    n = write_jsonl(path, ({"id": i, "ten": "Hà Nội"} for i in range(3)))
    assert n == 3
    lines = path.read_text(encoding="utf-8").splitlines()
    assert [json.loads(line)["id"] for line in lines] == [0, 1, 2]
    assert "Hà Nội" in lines[0]                              # ensure_ascii=False
    assert not path.with_name("data.jsonl.tmp").exists()


def test_B7_loi_giua_chung_khong_de_lai_file_do_dang(tmp_path):
    path = tmp_path / "data.jsonl"
    write_jsonl(path, [{"id": "cu"}])                        # dữ liệu tốt từ lần chạy trước

    def records():
        yield {"id": 1}
        raise TransientAPIError("page 2: HTTP 503")

    with pytest.raises(TransientAPIError):
        write_jsonl(path, records())
    assert path.read_text(encoding="utf-8").strip() == '{"id": "cu"}'   # file cũ còn nguyên
    assert not path.with_name("data.jsonl.tmp").exists()               # không còn file tạm


def test_B8_read_jsonl(tmp_path):
    path = tmp_path / "data.jsonl"
    path.write_text('{"id": 1}\n\n{"id": 2}\n', encoding="utf-8")
    rows = read_jsonl(path)
    assert isinstance(rows, types.GeneratorType)
    assert list(rows) == [{"id": 1}, {"id": 2}]


def test_B11_report_day(settings):
    raw = raw_orders_path(settings.output_dir, "2026-11-10")
    raw.parent.mkdir(parents=True)
    raw.write_text("\n".join(json.dumps(o, ensure_ascii=False) for o in load_orders("2026-11-10")),
                   encoding="utf-8")
    report = report_day(settings, "2026-11-10")
    assert (report["n_orders"], report["total_revenue"], report["n_customers"]) == (9, 2909000, 7)
    saved = json.loads((settings.output_dir / "reports" / "date=2026-11-10" / "report.json").read_text())
    assert saved["total_revenue"] == 2909000
