"""Phần B — Buổi 33: gọi API — status code → exception (B3), retry (B4), generator (B5, B6).

Không cần mock API: dùng FakeSession trả response giả.
"""

import types

import pytest
import requests

from conftest import FakeResponse, FakeSession, page
from order_pipeline.clients import orders_api
from order_pipeline.common.exceptions import APIError, AuthError, PayloadError, TransientAPIError

OK_PAGE = page(1, [{"order_id": "A"}], has_more=False)


def test_B3_200_tra_payload(settings):
    session = FakeSession([FakeResponse(200, OK_PAGE)])
    assert orders_api.fetch_page(session, settings, "2026-11-10", 1) == OK_PAGE
    call = session.calls[0]
    assert call["params"] == {"date": "2026-11-10", "page": 1}
    assert call["headers"] == {"X-API-Key": "test-key"}
    assert call["timeout"] == settings.timeout_seconds


@pytest.mark.parametrize("status, error", [
    (401, AuthError), (403, AuthError),
    (429, TransientAPIError), (500, TransientAPIError), (503, TransientAPIError),
    (400, APIError), (404, APIError),
])
def test_B3_status_code_thanh_exception(settings, status, error):
    session = FakeSession([FakeResponse(status, {"error": "x"})])
    with pytest.raises(error) as info:
        orders_api.fetch_page(session, settings, "2026-11-10", 1)
    assert info.value.status_code == status


def test_B3_404_khong_phai_loi_tam_thoi(settings):
    session = FakeSession([FakeResponse(404, {"error": "x"})])
    with pytest.raises(APIError) as info:
        orders_api.fetch_page(session, settings, "2026-11-10", 1)
    assert not isinstance(info.value, (AuthError, TransientAPIError))


def test_B3_sai_cau_truc(settings):
    bad = {"page": 2, "has_more": True, "data": {"order_list": []}}
    with pytest.raises(PayloadError):
        orders_api.fetch_page(FakeSession([FakeResponse(200, bad)]), settings, "2026-11-14", 2)


def test_B4_retry_cho_lau_dan(settings, monkeypatch):
    waits = []
    monkeypatch.setattr(orders_api.time, "sleep", waits.append)
    session = FakeSession([FakeResponse(503), requests.Timeout(), FakeResponse(200, OK_PAGE)])
    assert orders_api.fetch_page_with_retry(session, settings, "2026-11-13", 1) == OK_PAGE
    assert waits == [0.5, 1.0]                      # backoff_seconds = 0.5 → 0.5, 1.0


def test_B4_het_luot_retry(settings, monkeypatch):
    waits = []
    monkeypatch.setattr(orders_api.time, "sleep", waits.append)
    session = FakeSession([FakeResponse(503)] * 3)
    with pytest.raises(TransientAPIError):
        orders_api.fetch_page_with_retry(session, settings, "2026-11-13", 1)
    assert waits == [0.5, 1.0]
    assert len(session.calls) == 3


def test_B4_khong_retry_auth_error(settings, monkeypatch):
    monkeypatch.setattr(orders_api.time, "sleep", lambda s: None)
    session = FakeSession([FakeResponse(401), FakeResponse(200, OK_PAGE)])
    with pytest.raises(AuthError):
        orders_api.fetch_page_with_retry(session, settings, "2026-11-10", 1)
    assert len(session.calls) == 1


def _fake_pages(monkeypatch, pages):
    """Thay requests.Session bằng FakeSession trả lần lượt các page."""
    session = FakeSession([FakeResponse(200, p) for p in pages])
    monkeypatch.setattr(orders_api.requests, "Session", lambda: session)
    return session


def test_B5_iter_pages_den_khi_het(settings, monkeypatch):
    session = _fake_pages(monkeypatch, [page(1, [{"order_id": "A"}], True),
                                        page(2, [{"order_id": "B"}], True),
                                        page(3, [], False)])
    pages = orders_api.iter_pages(settings, "2026-11-10")
    assert isinstance(pages, types.GeneratorType)
    assert [p["page"] for p in pages] == [1, 2, 3]
    assert [c["params"]["page"] for c in session.calls] == [1, 2, 3]


def test_B5_iter_pages_luoi(settings, monkeypatch):
    session = _fake_pages(monkeypatch, [page(1, [], True), page(2, [], False)])
    pages = orders_api.iter_pages(settings, "2026-11-10")
    assert session.calls == []                      # chưa xin thì chưa gọi API
    next(pages)
    assert len(session.calls) == 1


def test_B6_iter_orders(settings, monkeypatch):
    _fake_pages(monkeypatch, [page(1, [{"order_id": "A"}, {"order_id": "B"}], True),
                              page(2, [{"order_id": "C"}], False)])
    orders = orders_api.iter_orders(settings, "2026-11-10")
    assert isinstance(orders, types.GeneratorType)
    assert [o["order_id"] for o in orders] == ["A", "B", "C"]
