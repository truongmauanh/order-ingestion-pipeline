"""
Mock Orders API — giả lập API đơn hàng của một hệ thống thương mại điện tử.

Chỉ dùng thư viện chuẩn của Python, không cần cài thêm gì.

Chạy trực tiếp (để terminal này mở suốt buổi):

    python mock_api/server.py               # http://127.0.0.1:8000
    python mock_api/server.py --port 9000   # đổi cổng

Hoặc bằng Docker: xem mock_api/Dockerfile và pipeline/docker-compose.yml.

Endpoint (chi tiết: docs/ORDERS_API.md):

    GET /health
    GET /api/v1/orders?date=YYYY-MM-DD&page=N        header bắt buộc: X-API-Key

Dữ liệu theo ngày:

    2026-11-10   3 page  x   5 đơn   dữ liệu của buổi 32
    2026-11-11   2 page              dữ liệu bài tập buổi 32
    2026-11-12 100 page  x 500 đơn   ngày sale lớn (50.000 đơn)
    2026-11-13   4 page  x   5 đơn   hệ thống nguồn chập chờn
    2026-11-14   3 page  x   5 đơn   hệ thống nguồn vừa nâng cấp
    ngày khác    không có đơn nào
"""

import argparse
import json
import os
import random
import threading
import time
import uuid
from datetime import date, datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

DATA_DIR = Path(__file__).resolve().parent / "data"
API_KEY = os.getenv("MOCK_API_KEY", "de-k33-secret")
VN_TZ = timezone(timedelta(hours=7))

BIG_DAY, BIG_PAGES, BIG_PAGE_SIZE = "2026-11-12", 100, 500
FLAKY_DAY, BROKEN_DAY = "2026-11-13", "2026-11-14"
SMALL_PAGES, SMALL_PAGE_SIZE = {FLAKY_DAY: 4, BROKEN_DAY: 3}, 5

# Lỗi "thoáng qua": lần gọi đầu bị lỗi, gọi lại trong vòng FLAKY_WINDOW giây thì thành công.
FLAKY_WINDOW = 5
SLOW_SECONDS = 3
_last_failure: Dict[Tuple[str, int], float] = {}
_lock = threading.Lock()


# ---------------------------------------------------------------------------
# Sinh dữ liệu
# ---------------------------------------------------------------------------
CITIES = ["Ha Noi", "ha noi", " Ho Chi Minh ", "HCM", "Tp HCM", "Da Nang", "Hai Phong", "Can Tho", "HN", None]
STATUSES = ["SUCCESS"] * 6 + ["success", " Success ", "FAILED", "CANCELLED", "PENDING"]
PRODUCTS = [("SP01", "Ao thun", 150000), ("SP02", "Quan jean", 450000), ("SP03", "Giay the thao", 200000),
            ("SP04", "Tat", 50000), ("SP05", "Mu luoi trai", 80000), ("SP06", "Ao khoac", 350000)]
METHODS = ["COD", "CARD", "BANK"]


def make_order(day: str, n: int) -> dict:
    """Sinh 1 đơn hàng giả lập. Cùng (day, n) luôn sinh ra cùng một đơn.

    Args:
        day (str): Ngày nghiệp vụ "YYYY-MM-DD" — quyết định created_at và tiền tố order_id.
        n (int): Số thứ tự đơn trong ngày, bắt đầu từ 1.

    Returns:
        dict: Một order đúng cấu trúc của API (order_id, status, customer, shipping,
            items, payment, created_at, updated_at), có giá trị chưa chuẩn hóa như dữ liệu thật.
    """
    rng = random.Random(f"{day}-{n}")
    items = []
    for sku, name, price in rng.sample(PRODUCTS, rng.randint(1, 3)):
        items.append({"sku": sku, "name": name, "qty": rng.randint(1, 3), "price": price})
    amount = sum(i["qty"] * i["price"] for i in items)
    created = datetime.fromisoformat(f"{day}T00:00:00+07:00") + timedelta(seconds=rng.randint(0, 86399))
    updated = created + timedelta(minutes=rng.choice([0, 0, 0, 5, 30]))
    city = rng.choice(CITIES)
    return {
        "order_id": f"ORD-{day[-2:]}{n:05d}",
        "status": rng.choice(STATUSES),
        "customer": {"id": f"C{rng.randint(1, 5000):04d}", "name": "Khach Hang", "email": f"kh{n}@mail.com"},
        "shipping": {"fee": 30000, "address": {"city": city} if city else {}},
        "items": items,
        "payment": {"method": rng.choice(METHODS), "amount": str(amount) if rng.random() < 0.2 else amount},
        "created_at": created.isoformat(),
        "updated_at": updated.isoformat(),
    }


def load_file_page(day: str, page: int) -> Optional[Tuple[List[dict], bool]]:
    """Đọc 1 page từ file data/<day>/page_NNN.json (dữ liệu buổi 32).

    Args:
        day (str): Ngày nghiệp vụ "YYYY-MM-DD".
        page (int): Số trang, bắt đầu từ 1.

    Returns:
        Optional[Tuple[List[dict], bool]]: (danh sách order, has_more) nếu file tồn tại;
            None nếu không có file cho ngày / trang này.
    """
    path = DATA_DIR / day / f"page_{page:03d}.json"
    if not path.exists():
        return None
    payload = json.loads(path.read_text(encoding="utf-8"))
    return payload["data"]["orders"], payload["has_more"]


def get_page(day: str, page: int) -> Tuple[List[dict], int, bool]:
    """Lấy dữ liệu của 1 page: ưu tiên file có sẵn, nếu không thì sinh dữ liệu giả lập.

    Args:
        day (str): Ngày nghiệp vụ "YYYY-MM-DD".
        page (int): Số trang, bắt đầu từ 1.

    Returns:
        Tuple[List[dict], int, bool]: (danh sách order, page_size, has_more).
            Ngày không có dữ liệu → ([], 0, False); page vượt trang cuối → ([], page_size, False).
    """
    file_page = load_file_page(day, page)
    if file_page is not None:
        orders, has_more = file_page
        return orders, len(orders), has_more
    if day == BIG_DAY:
        n_pages, size = BIG_PAGES, BIG_PAGE_SIZE
    elif day in SMALL_PAGES:
        n_pages, size = SMALL_PAGES[day], SMALL_PAGE_SIZE
    else:
        return [], 0, False
    if page > n_pages:
        return [], size, False
    start = (page - 1) * size
    orders = [make_order(day, n) for n in range(start + 1, start + size + 1)]
    return orders, size, page < n_pages


def first_call_fails(key: Tuple[str, int]) -> bool:
    """Quyết định có giả lập lỗi cho request này không ("lỗi thoáng qua").

    Lần gọi đầu tiên sau một khoảng yên lặng FLAKY_WINDOW giây thì lỗi; gọi lại
    trong vòng FLAKY_WINDOW giây thì thành công. An toàn khi nhiều request chạy song song.

    Args:
        key (Tuple[str, int]): (ngày, số trang) của request.

    Returns:
        bool: True nếu request này phải giả lập lỗi; False nếu phải trả dữ liệu bình thường.
    """
    with _lock:
        now = time.monotonic()
        if now - _last_failure.get(key, -FLAKY_WINDOW) > FLAKY_WINDOW:
            _last_failure[key] = now
            return True
        return False


# ---------------------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------------------
class Handler(BaseHTTPRequestHandler):
    """Xử lý từng HTTP request gửi tới mock API (mỗi request chạy trong 1 thread riêng)."""

    server_version = "MockOrdersAPI/1.0"

    def log_message(self, fmt: str, *args) -> None:  # noqa: D401
        """In 1 dòng log gọn cho mỗi request (thay cho log mặc định của http.server).

        Args:
            fmt (str): Chuỗi định dạng của http.server (không dùng).
            *args: Các giá trị kèm theo; args[1] là HTTP status code.

        Returns:
            None
        """
        print(f"{datetime.now():%H:%M:%S}  {self.command} {self.path}  ->  {args[1] if len(args) > 1 else ''}")

    def send_json(self, status: int, body: dict, headers: Optional[Dict[str, str]] = None) -> None:
        """Gửi response dạng JSON.

        Args:
            status (int): HTTP status code, ví dụ 200, 401.
            body (dict): Nội dung response, được chuyển thành JSON (UTF-8).
            headers (Optional[Dict[str, str]]): Header bổ sung, ví dụ {"Retry-After": "1"}.

        Returns:
            None. Client đã ngắt kết nối (ví dụ do timeout) thì bỏ qua, không báo lỗi.
        """
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            for k, v in (headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self) -> None:  # noqa: N802
        """Xử lý request GET: /health và /api/v1/orders.

        Kiểm tra lần lượt: endpoint → API key → tham số → kịch bản sự cố của ngày → trả dữ liệu.

        Returns:
            None. Response được gửi qua `send_json`:
            200 dữ liệu · 400 sai tham số · 401 sai key · 404 sai endpoint · 503 quá tải (ngày 13/11).
        """
        url = urlparse(self.path)
        if url.path == "/health":
            return self.send_json(200, {"status": "ok"})
        if url.path != "/api/v1/orders":
            return self.send_json(404, {"error": "not_found", "message": f"Không có endpoint {url.path}"})

        if self.headers.get("X-API-Key") != API_KEY:
            return self.send_json(401, {"error": "unauthorized", "message": "Thiếu hoặc sai X-API-Key"})

        query = parse_qs(url.query)
        day = (query.get("date") or [""])[0]
        try:
            date.fromisoformat(day)
            page = int((query.get("page") or ["1"])[0])
            if page < 1:
                raise ValueError
        except ValueError:
            return self.send_json(400, {"error": "bad_request",
                                        "message": "Cần tham số date=YYYY-MM-DD và page là số nguyên >= 1"})

        # --- Ngày hệ thống nguồn chập chờn ------------------------------------
        if day == FLAKY_DAY and page == 2 and first_call_fails((day, page)):
            return self.send_json(503, {"error": "service_unavailable", "message": "Hệ thống đang quá tải, thử lại sau"},
                                  headers={"Retry-After": "1"})
        if day == FLAKY_DAY and page == 3 and first_call_fails((day, page)):
            time.sleep(SLOW_SECONDS)

        orders, page_size, has_more = get_page(day, page)
        data_key = "order_list" if (day == BROKEN_DAY and page == 2) else "orders"   # ngày đổi schema
        return self.send_json(200, {
            "request_id": f"req-{uuid.uuid4().hex[:12]}",
            "page": page,
            "page_size": page_size,
            "has_more": has_more,
            "generated_at": datetime.now(VN_TZ).isoformat(timespec="seconds"),
            "data": {data_key: orders},
        })


def main() -> None:
    """Đọc tham số --host / --port rồi chạy server cho tới khi bấm Ctrl+C.

    Returns:
        None
    """
    parser = argparse.ArgumentParser(description="Mock Orders API")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Mock Orders API đang chạy tại http://{args.host}:{args.port}   (Ctrl+C để dừng)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nĐã dừng server.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
