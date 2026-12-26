"""Phần B — Buổi 33: dòng lệnh --from / --to (B10a), chạy nhiều ngày (B10b), exit code (B10c)."""

import pytest

from order_pipeline import cli
from order_pipeline.common.exceptions import AuthError, PayloadError


def test_B10a_parse_args_mot_ngay():
    args = cli.parse_args(["--from", "2026-11-10"])
    assert (args.start, args.end, args.report) == ("2026-11-10", "2026-11-10", False)


def test_B10a_parse_args_khoang_ngay():
    args = cli.parse_args(["--from", "2026-11-10", "--to", "2026-11-14", "--report"])
    assert (args.start, args.end, args.report) == ("2026-11-10", "2026-11-14", True)


@pytest.mark.parametrize("argv", [
    [],                                              # thiếu --from
    ["--from", "2026-13-01"],                        # sai ngày
    ["--from", "2026-11-12", "--to", "2026-11-10"],  # --to < --from
])
def test_B10a_sai_tham_so_exit_code_2(argv):
    with pytest.raises(SystemExit) as info:
        cli.parse_args(argv)
    assert info.value.code == 2


def test_B10b_ngay_loi_khong_lam_dung_ngay_khac(settings, monkeypatch, caplog):
    def fake_ingest(settings, day):
        if day == "2026-11-14":
            raise PayloadError("page 2: thiếu data.orders")
    monkeypatch.setattr(cli, "ingest_day", fake_ingest)
    results = cli.run(settings, ["2026-11-13", "2026-11-14", "2026-11-15"])
    assert results == {"2026-11-13": True, "2026-11-14": False, "2026-11-15": True}
    assert "2026-11-14" in caplog.text and "PayloadError" in caplog.text


def test_B10b_auth_error_dung_ngay(settings, monkeypatch):
    called = []

    def fake_ingest(settings, day):
        called.append(day)
        raise AuthError("HTTP 401", 401)
    monkeypatch.setattr(cli, "ingest_day", fake_ingest)
    with pytest.raises(AuthError):
        cli.run(settings, ["2026-11-10", "2026-11-11"])
    assert called == ["2026-11-10"]


def test_B10c_exit_code(settings, monkeypatch):
    monkeypatch.setattr(cli, "load_settings", lambda: settings)
    monkeypatch.setattr(cli, "run", lambda s, days, report=False: {d: True for d in days})
    assert cli.main(["--from", "2026-11-10", "--to", "2026-11-11"]) == 0
    monkeypatch.setattr(cli, "run", lambda s, days, report=False: {d: d != "2026-11-11" for d in days})
    assert cli.main(["--from", "2026-11-10", "--to", "2026-11-11"]) == 1
