"""Phần A — Buổi 32: bóc tách JSON, làm sạch, lọc trùng, tổng hợp (transforms/orders.py, storage/paths.py)."""

from datetime import datetime

from conftest import load_orders
from order_pipeline.storage.paths import partition_path
from order_pipeline.transforms.orders import (
    build_report, clean_city, clean_row, clean_text, dedupe_latest, dig, flatten_order, is_valid, parse_ts, to_int,
)


def test_A1_dig_lay_gia_tri_long_nhau():
    order = {"shipping": {"address": {"city": "Ha Noi"}}, "payment": None}
    assert dig(order, "shipping.address.city") == "Ha Noi"
    assert dig(order, "order_id") is None


def test_A1_dig_tang_thieu_hoac_none_khong_crash():
    order = {"shipping": {"fee": 30000}, "payment": None}
    assert dig(order, "shipping.address.city") is None          # thiếu address
    assert dig(order, "payment.amount") is None                 # payment = None
    assert dig(order, "payment.amount", default=0) == 0
    assert dig(None, "a.b") is None


def test_A2_flatten_order():
    order = load_orders("2026-11-10")[0]
    assert flatten_order(order) == {
        "order_id": "ORD-1001", "status": "SUCCESS", "customer_id": "C01", "city": "Ha Noi",
        "payment_method": "COD", "amount": 300000,
        "created_at": "2026-11-10T08:05:00+07:00", "updated_at": "2026-11-10T08:05:00+07:00",
    }


def test_A2_flatten_order_thieu_field():
    row = flatten_order({"order_id": "X", "payment": None, "shipping": {}})
    assert row["order_id"] == "X"
    assert row["amount"] is None and row["city"] is None and row["status"] is None


def test_A3_clean_text():
    assert clean_text(" Success ", "upper") == "SUCCESS"
    assert clean_text("  An.Nguyen@Gmail.com ", "lower") == "an.nguyen@gmail.com"
    assert clean_text(" nguyen van an ", "title") == "Nguyen Van An"
    assert clean_text("  giu nguyen ") == "giu nguyen"
    assert clean_text(None, "upper") is None


def test_A4_clean_city():
    assert clean_city("HCM") == "Ho Chi Minh"
    assert clean_city("Tp HCM") == "Ho Chi Minh"
    assert clean_city(" ho chi minh ") == "Ho Chi Minh"
    assert clean_city("hn") == "Ha Noi"
    assert clean_city("da nang ") == "Da Nang"
    assert clean_city(None) == "UNKNOWN"
    assert clean_city("   ") == "UNKNOWN"


def test_A5_to_int():
    assert to_int(300000) == 300000
    assert to_int("450000") == 450000
    assert to_int("530.000") == 530000
    assert to_int("1,250,000") == 1250000
    assert to_int(" 99000 ") == 99000
    assert to_int("abc") is None
    assert to_int(None) is None


def test_A6_parse_ts():
    dt = parse_ts("2026-11-10T14:00:00+07:00")
    assert isinstance(dt, datetime)
    assert (dt.year, dt.month, dt.day, dt.hour) == (2026, 11, 10, 14)
    assert dt.utcoffset().total_seconds() == 7 * 3600
    assert parse_ts(None) is None
    assert parse_ts("10/11/2026") is None


def test_A7_dedupe_latest_giu_ban_moi_nhat():
    rows = [
        {"order_id": "ORD-1004", "status": "PENDING", "updated_at": datetime(2026, 11, 10, 10, 20)},
        {"order_id": "ORD-1005", "status": "SUCCESS", "updated_at": datetime(2026, 11, 10, 11, 0)},
        {"order_id": "ORD-1004", "status": "SUCCESS", "updated_at": datetime(2026, 11, 10, 14, 0)},
        {"order_id": "ORD-1005", "status": "SUCCESS", "updated_at": datetime(2026, 11, 10, 11, 0)},
    ]
    unique = dedupe_latest(rows)
    assert [r["order_id"] for r in unique] == ["ORD-1004", "ORD-1005"]   # thứ tự lần đầu xuất hiện
    assert unique[0]["status"] == "SUCCESS"                               # bản PENDING cũ hơn bị thay


def test_A7_dedupe_latest_cung_thoi_gian_giu_ban_dau():
    t = datetime(2026, 11, 10, 8, 0)
    rows = [{"order_id": "A", "v": 1, "updated_at": t}, {"order_id": "A", "v": 2, "updated_at": t}]
    assert dedupe_latest(rows) == [{"order_id": "A", "v": 1, "updated_at": t}]


def test_A8_is_valid():
    assert is_valid({"status": "SUCCESS", "amount": 100}) is True
    assert is_valid({"status": "FAILED", "amount": 100}) is False
    assert is_valid({"status": "SUCCESS", "amount": None}) is False
    assert is_valid({"status": "SUCCESS", "amount": 0}) is False
    assert is_valid({"status": "SUCCESS", "amount": -5}) is False


def test_A_tong_hop_ngay_10_11():
    """Ghép A1 → A9 trên dữ liệu thật ngày 10/11 — chỉ qua khi mọi TODO phần A đã xong."""
    rows = [clean_row(flatten_order(o)) for o in load_orders("2026-11-10")]
    valid = [r for r in dedupe_latest(rows) if is_valid(r)]
    report = build_report(valid)
    assert report == {
        "n_orders": 9,
        "revenue_by_city": {"Ha Noi": 540000, "Ho Chi Minh": 1290000, "UNKNOWN": 450000,
                            "Hai Phong": 530000, "Da Nang": 99000},
        "total_revenue": 2909000,
        "n_customers": 7,
    }


def test_A9_build_report_nhan_generator():
    rows = (r for r in [{"city": "Ha Noi", "amount": 100, "customer_id": "C1"},
                        {"city": "Ha Noi", "amount": 50, "customer_id": "C1"}])
    assert build_report(rows) == {"n_orders": 2, "revenue_by_city": {"Ha Noi": 150},
                                  "total_revenue": 150, "n_customers": 1}


def test_A10_partition_path():
    assert partition_path("2026-11-10") == "year=2026/month=11/day=10"
    assert partition_path("2027-01-05") == "year=2027/month=01/day=05"
