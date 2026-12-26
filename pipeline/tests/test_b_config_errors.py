"""Phần B — Buổi 33: custom exception (B1), đọc cấu hình từ biến môi trường (B2), xử lý ngày (B9)."""

import pytest

from order_pipeline.common.dates import date_range
from order_pipeline.common.exceptions import (
    APIError, AuthError, ConfigError, IngestionError, PayloadError, TransientAPIError,
)
from order_pipeline.config.settings import _number, _require


def test_B1_cay_ke_thua_exception():
    assert issubclass(ConfigError, IngestionError)
    assert issubclass(APIError, IngestionError)
    assert issubclass(PayloadError, IngestionError)
    assert issubclass(AuthError, APIError)
    assert issubclass(TransientAPIError, APIError)
    assert not issubclass(PayloadError, APIError)


def test_B1_bat_loi_goc_bat_duoc_loi_con():
    with pytest.raises(IngestionError):
        raise AuthError("sai key", 401, "http://x")


def test_B2_require_co_gia_tri(monkeypatch):
    monkeypatch.setenv("BT_URL", "  http://api  ")
    assert _require("BT_URL") == "http://api"


def test_B2_require_thieu_hoac_rong(monkeypatch):
    monkeypatch.delenv("BT_KHONG_CO", raising=False)
    monkeypatch.setenv("BT_RONG", "   ")
    with pytest.raises(ConfigError, match="BT_KHONG_CO"):
        _require("BT_KHONG_CO")
    with pytest.raises(ConfigError):
        _require("BT_RONG")


def test_B2_number(monkeypatch):
    monkeypatch.setenv("BT_TIMEOUT", "2.5")
    monkeypatch.setenv("BT_RETRIES", "5")
    monkeypatch.delenv("BT_KHONG_CO", raising=False)
    assert _number("BT_TIMEOUT", "1") == 2.5
    assert _number("BT_RETRIES", "3", cast=int) == 5
    assert _number("BT_KHONG_CO", "3", cast=int) == 3


def test_B2_number_sai_dinh_dang(monkeypatch):
    monkeypatch.setenv("BT_BAD", "ba")
    with pytest.raises(ConfigError, match="BT_BAD"):
        _number("BT_BAD", "3", cast=int)


def test_B9_date_range():
    assert date_range("2026-11-10", "2026-11-12") == ["2026-11-10", "2026-11-11", "2026-11-12"]
    assert date_range("2026-11-10", "2026-11-10") == ["2026-11-10"]
    assert date_range("2026-11-30", "2026-12-01") == ["2026-11-30", "2026-12-01"]


def test_B9_date_range_nguoc():
    with pytest.raises(ValueError):
        date_range("2026-11-12", "2026-11-10")
