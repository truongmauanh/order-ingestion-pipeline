"""
Biến đổi đơn hàng — kiến thức buổi 32: dict, list, set, for, if, xử lý chuỗi, datetime.

Mọi hàm ở đây là hàm "thuần": nhận dữ liệu vào, trả dữ liệu ra — không gọi API,
không đọc / ghi file. Vì vậy test rất dễ: tests/test_a_transforms.py.

Hai loại "dòng":
- dòng phẳng (flat row): output của `flatten_order`, giá trị còn nguyên trạng như API trả.
- dòng sạch (clean row): output của `clean_row`, giá trị đã chuẩn hóa và đúng kiểu.
"""

from datetime import datetime
from typing import Any, Iterable, List, Optional

ORDER_FIELDS = {                    # tên cột trong dòng phẳng → đường dẫn trong order lồng nhau
    "order_id":       "order_id",
    "status":         "status",
    "customer_id":    "customer.id",
    "city":           "shipping.address.city",
    "payment_method": "payment.method",
    "amount":         "payment.amount",
    "created_at":     "created_at",
    "updated_at":     "updated_at",
}
CITY_ALIASES = {"hcm": "Ho Chi Minh", "tp hcm": "Ho Chi Minh", "hn": "Ha Noi"}
UNKNOWN_CITY = "UNKNOWN"
VALID_STATUS = "SUCCESS"


# --- Bóc tách ----------------------------------------------------------------
def dig(data: Optional[dict], path: str, default: Any = None) -> Any:
    """Lấy giá trị nằm sâu trong dict lồng nhau theo đường dẫn dạng "a.b.c"."""
    current = data
    for key in path.split("."):
        current = current.get(key) if isinstance(current, dict) else None
    return default if current is None else current


def flatten_order(order: dict) -> dict:
    """Biến 1 order lồng nhau thành 1 dòng phẳng theo bảng ánh xạ ORDER_FIELDS."""
    return {col: dig(order, path) for col, path in ORDER_FIELDS.items()}


# --- Làm sạch ----------------------------------------------------------------
def clean_text(raw: Optional[str], case: str = "keep") -> Optional[str]:
    """Bỏ khoảng trắng hai đầu rồi đổi kiểu chữ."""
    if raw is None:
        return None
    text = raw.strip()
    if case == "upper":
        return text.upper()
    if case == "lower":
        return text.lower()
    if case == "title":
        return text.title()
    return text


def clean_city(raw: Optional[str]) -> str:
    """Chuẩn hóa tên thành phố: gộp các cách viết khác nhau về một tên."""
    city = clean_text(raw)
    if not city:
        return UNKNOWN_CITY
    return CITY_ALIASES.get(city.lower(), city.title())


def to_int(raw: Any) -> Optional[int]:
    """Đổi số tiền về số nguyên."""
    if raw is None or isinstance(raw, int):
        return raw
    digits = str(raw).strip().replace(".", "").replace(",", "")
    return int(digits) if digits.isdigit() else None


def parse_ts(raw: Optional[str]) -> Optional[datetime]:
    """Đổi chuỗi thời gian ISO 8601 thành datetime."""
    try:
        return datetime.fromisoformat(raw)
    except (TypeError, ValueError):
        return None


def clean_row(row: dict) -> dict:
    """Làm sạch 1 dòng phẳng (output của `flatten_order`)."""
    return {
        "order_id":       clean_text(row["order_id"], "upper"),
        "status":         clean_text(row["status"], "upper"),
        "customer_id":    row["customer_id"],
        "city":           clean_city(row["city"]),
        "payment_method": row["payment_method"],
        "amount":         to_int(row["amount"]),
        "created_at":     parse_ts(row["created_at"]),
        "updated_at":     parse_ts(row["updated_at"]),
    }


# --- Lọc trùng & hợp lệ ------------------------------------------------------
def dedupe_latest(rows: Iterable[dict], key: str = "order_id", order_by: str = "updated_at") -> List[dict]:
    """Lọc trùng: mỗi giá trị của `key` chỉ giữ 1 dòng — dòng có `order_by` lớn nhất (mới nhất)."""
    latest = {}
    for row in rows:
        k = row[key]
        if k not in latest:
            latest[k] = row
        else:
            new_ts, cur_ts = row[order_by], latest[k][order_by]
            if new_ts is not None and (cur_ts is None or new_ts > cur_ts):
                latest[k] = row
    return list(latest.values())


def is_valid(row: dict) -> bool:
    """Kiểm tra 1 dòng sạch có phải đơn thành công hợp lệ không."""
    return row["status"] == VALID_STATUS and row["amount"] is not None and row["amount"] > 0


# --- Tổng hợp ----------------------------------------------------------------
def build_report(rows: Iterable[dict]) -> dict:
    """Tính 3 chỉ số của bài toán, trong 1 lần duyệt → dùng được với generator."""
    n_orders, revenue_by_city, customers = 0, {}, set()
    for row in rows:
        n_orders += 1
        city = row["city"]
        revenue_by_city[city] = revenue_by_city.get(city, 0) + row["amount"]
        if row["customer_id"] is not None:
            customers.add(row["customer_id"])
    return {
        "n_orders": n_orders,
        "revenue_by_city": revenue_by_city,
        "total_revenue": sum(revenue_by_city.values()),
        "n_customers": len(customers),
    }