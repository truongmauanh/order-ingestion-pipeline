"""
Client gọi Orders API.

    fetch_page              1 lần gọi HTTP; mọi lỗi được đổi thành custom exception
    fetch_page_with_retry   retry khi gặp TransientAPIError, chờ lâu dần (exponential backoff)
    iter_pages              generator: lần lượt từng page, cho tới khi has_more = False
    iter_orders             generator: lần lượt từng order của mọi page
"""

import logging
import time
from typing import Any, Iterator

import requests

from ..common.exceptions import APIError, AuthError, PayloadError, TransientAPIError
from ..config import Settings

log = logging.getLogger(__name__)

ORDERS_ENDPOINT = "/api/v1/orders"
RETRYABLE_STATUS = {429, 500, 502, 503, 504}


def validate_page(payload: Any, page: int) -> None:
    """Kiểm tra response có đúng cấu trúc {"has_more": bool, "data": {"orders": [...]}}."""
    if not isinstance(payload, dict):
        raise PayloadError(f"page {page}: response không phải JSON object")
    orders = (payload.get("data") or {}).get("orders")
    if not isinstance(orders, list):
        keys = list((payload.get("data") or {}).keys())
        raise PayloadError(f"page {page}: thiếu data.orders (data chỉ có các key: {keys})")
    if not isinstance(payload.get("has_more"), bool):
        raise PayloadError(f"page {page}: thiếu has_more")


def fetch_page(session: requests.Session, settings: Settings, day: str, page: int) -> dict:
    """Gọi API lấy 1 page đơn hàng (1 lần gọi HTTP, không retry)."""
    url = settings.api_url + ORDERS_ENDPOINT
    try:
        response = session.get(
            url,
            params={"date": day, "page": page},
            headers={"X-API-Key": settings.api_key},
            timeout=settings.timeout_seconds,
        )
    except requests.Timeout as e:
        raise TransientAPIError(f"page {page}: không phản hồi sau {settings.timeout_seconds}s", url=url) from e
    except requests.ConnectionError as e:
        raise TransientAPIError(f"page {page}: không kết nối được tới {settings.api_url}", url=url) from e

    status = response.status_code
    if status in (401, 403):
        raise AuthError(f"API từ chối truy cập (HTTP {status}) — kiểm tra ORDERS_API_KEY", status, url)
    if status in RETRYABLE_STATUS:
        raise TransientAPIError(f"page {page}: HTTP {status}", status, url)
    if status != 200:
        raise APIError(f"page {page}: HTTP {status} — {response.text[:200]}", status, url)

    try:
        payload = response.json()
    except ValueError as e:
        raise PayloadError(f"page {page}: response không phải JSON") from e
    validate_page(payload, page)
    return payload


def fetch_page_with_retry(session: requests.Session, settings: Settings, day: str, page: int) -> dict:
    """Gọi `fetch_page`; gặp lỗi tạm thời thì chờ rồi thử lại, chờ lâu dần 1s, 2s, 4s…"""
    for attempt in range(1, settings.max_retries + 1):
        try:
            return fetch_page(session, settings, day, page)
        except TransientAPIError as e:
            if attempt == settings.max_retries:
                log.error("page=%s thất bại sau %s lần thử: %s", page, attempt, e)
                raise
            wait = settings.backoff_seconds * (2 ** (attempt - 1))
            log.warning("page=%s lần %s/%s lỗi: %s -> thử lại sau %.0fs",
                        page, attempt, settings.max_retries, e, wait)
            time.sleep(wait)


def iter_pages(settings: Settings, day: str) -> Iterator[dict]:
    """Generator: lần lượt từng page của 1 ngày, dừng khi `has_more` là False."""
    with requests.Session() as session:
        page = 1
        while True:
            payload = fetch_page_with_retry(session, settings, day, page)
            log.debug("page=%s: %s order", page, len(payload["data"]["orders"]))
            yield payload
            if not payload["has_more"]:
                break
            page += 1


def iter_orders(settings: Settings, day: str) -> Iterator[dict]:
    """Generator: lần lượt từng order của mọi page trong 1 ngày."""
    n_pages = n_orders = 0
    for payload in iter_pages(settings, day):
        n_pages += 1
        for order in payload["data"]["orders"]:
            n_orders += 1
            yield order
    log.info("Đã lấy %s order từ %s page (ngày %s)", n_orders, n_pages, day)