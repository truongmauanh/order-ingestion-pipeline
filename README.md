# Bài tập tổng hợp — Order Pipeline (Docker · Python cơ bản · Python cho Ingestion)

> 📝 **Bản bài tập.** Code pipeline đã có sẵn khung hoàn chỉnh, các bước đã học được để trống (`TODO`). Điền hết TODO → chạy được cả pipeline bằng Docker.

Một job lấy dữ liệu "thật" như ở công ty: gọi **Orders API** theo ngày, ghi dữ liệu thô vào data lake, làm sạch, lọc trùng và tính báo cáo — tất cả chạy trong **Docker**.

```
 ┌──────────────┐  HTTP + X-API-Key  ┌──────────────────────────────────────────────────────────────┐
 │  mock-api    │ ◀───────────────── │  pipeline   python -m order_pipeline --from ... --to ...     │
 │  (container) │ ──── JSON ───────▶ │  gọi API → output/raw/... → làm sạch → output/reports/...    │
 └──────────────┘                    └──────────────────────────────────────────────────────────────┘
```

## 📁 Cấu trúc

```
.
├── mock_api/                       ✅ ĐÃ XONG — không cần sửa
│   ├── server.py                   Mock Orders API (chỉ dùng thư viện chuẩn)
│   ├── data/                       Dữ liệu ngày 10/11, 11/11
│   └── Dockerfile                  Image của mock API
└── pipeline/
    ├── Dockerfile                  ✍️ TODO C1–C7
    ├── docker-compose.yml          ✍️ TODO C8–C13 — chạy mock-api + pipeline
    ├── requirements.txt            Thư viện để chạy
    ├── requirements-dev.txt        + pytest để kiểm tra bài
    ├── .env.example                Mẫu cấu hình → copy thành .env
    ├── order_pipeline/             Package chính — chạy: python -m order_pipeline
    │   ├── __main__.py             điểm vào của `python -m order_pipeline`
    │   ├── cli.py                  ✍️ B10 — tham số --from / --to, chạy từng ngày, exit code
    │   ├── config/settings.py      ✍️ B2  — đọc biến môi trường → Settings
    │   ├── common/
    │   │   ├── exceptions.py       ✍️ B1  — cây custom exception
    │   │   ├── logging_config.py   cấu hình logging
    │   │   └── dates.py            ✍️ B9  — date_range
    │   ├── clients/orders_api.py   ✍️ B3–B6 — status code → exception, retry, generator
    │   ├── storage/
    │   │   ├── jsonl.py            ✍️ B7–B8 — ghi file an toàn, đọc file bằng generator
    │   │   └── paths.py            ✍️ A10 — partition path
    │   ├── transforms/orders.py    ✍️ A1–A9 — bóc tách JSON, làm sạch, lọc trùng, tổng hợp
    │   └── jobs/
    │       ├── ingest_orders.py    API → file raw
    │       └── daily_report.py     ✍️ B11 — file raw → báo cáo (nối các generator)
    └── tests/                      pytest — mỗi TODO có test riêng
```

## ✍️ Danh sách TODO

Tìm nhanh trong VS Code: **Ctrl/Cmd + Shift + F** → gõ `TODO A5`.

### Phần A — Python cơ bản: dict, list, set, chuỗi, datetime (buổi 32)

| TODO | File | Việc cần làm |
|---|---|---|
| A1 | `transforms/orders.py` | `dig`: lấy giá trị lồng nhau "a.b.c", tầng thiếu không crash |
| A2 | `transforms/orders.py` | `flatten_order`: order lồng nhau → dòng phẳng |
| A3 | `transforms/orders.py` | `clean_text`: strip, upper / lower / title |
| A4 | `transforms/orders.py` | `clean_city`: tra bảng mapping |
| A5 | `transforms/orders.py` | `to_int`: `"530.000"` → `530000` |
| A6 | `transforms/orders.py` | `parse_ts`: chuỗi → datetime, sai thì `None` |
| A7 | `transforms/orders.py` | `dedupe_latest`: lọc trùng, giữ bản mới nhất |
| A8 | `transforms/orders.py` | `is_valid`: đơn hợp lệ |
| A9 | `transforms/orders.py` | `build_report`: dict cộng dồn, set đếm khách |
| A10 | `storage/paths.py` | `partition_path`: `year=2026/month=11/day=10` |

### Phần B — Python cho Ingestion: .env, exception, retry, generator, file, CLI (buổi 33)

| TODO | File | Việc cần làm |
|---|---|---|
| B1 | `common/exceptions.py` | sửa lớp cha cho đúng cây kế thừa |
| B2 | `config/settings.py` | `_require`, `_number`: đọc biến môi trường, sai thì `ConfigError` |
| B3 | `clients/orders_api.py` | HTTP status → `AuthError` / `TransientAPIError` / `APIError` |
| B4 | `clients/orders_api.py` | thời gian chờ retry: 1x, 2x, 4x… |
| B5 | `clients/orders_api.py` | `iter_pages`: generator đi qua các trang |
| B6 | `clients/orders_api.py` | `iter_orders`: generator từng order |
| B7 | `storage/jsonl.py` | `write_jsonl`: ghi file tạm → đổi tên |
| B8 | `storage/jsonl.py` | `read_jsonl`: generator đọc từng dòng |
| B9 | `common/dates.py` | `date_range`: các ngày từ `--from` đến `--to` |
| B10 | `cli.py` | tham số dòng lệnh, chạy từng ngày, exit code |
| B11 | `jobs/daily_report.py` | nối các bước bằng generator |

### Phần C — Docker

| TODO | File | Việc cần làm |
|---|---|---|
| C1–C7 | `pipeline/Dockerfile` | `FROM`, `WORKDIR`, `COPY`, `RUN pip install`, `ENTRYPOINT`, `CMD` |
| C8–C13 | `pipeline/docker-compose.yml` | `build`, `ports`, `env_file`, URL giữa 2 container, `volumes`, `depends_on` |

> 💡 Nên làm theo thứ tự **A → B → C**: một số test của phần B dùng hàm của phần A (ví dụ B11 cần A1–A10).

## ⚙️ Cài đặt

Yêu cầu: **Python ≥ 3.9**, **Docker Desktop** (cho phần C).

```bash
cd pipeline
python -m venv --copies .venv
source .venv/bin/activate                 # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

cp .env.example .env                      # Windows: copy .env.example .env
#   -> mở .env, điền ORDERS_API_KEY = de-k33-secret
```

## ✅ Kiểm tra bài làm

Đứng trong thư mục `pipeline/`:

```bash
pytest                                    # tất cả
pytest tests/test_a_transforms.py         # chỉ phần A
pytest -k A5                              # chỉ TODO A5
pytest -k "A or B1"                       # nhiều phần
```

| Thông báo lỗi | Nghĩa là |
|---|---|
| `NotImplementedError: TODO A2: flatten_order` | chưa làm TODO đó (xóa dòng `raise NotImplementedError(...)` rồi viết code) |
| `NameError: name '___' is not defined` | còn chỗ `___` chưa điền |
| `AssertionError` | đã làm nhưng kết quả chưa đúng — đọc dòng `assert` để biết mong đợi gì |

`tests/test_z_end_to_end.py` tự bật mock API và chạy cả pipeline — qua được test này là phần A, B đã chạy đúng thật.

## ▶️ Chạy pipeline trên máy (không Docker)

Terminal 1 — bật mock API (để mở):

```bash
python ../mock_api/server.py
```

Terminal 2 — trong `pipeline/`, đã kích hoạt `.venv`:

```bash
python -m order_pipeline --from 2026-11-10 --report
python -m order_pipeline --from 2026-11-10 --to 2026-11-14 --report
python -m order_pipeline --help
```

## 🐳 Chạy bằng Docker

Đứng trong thư mục `pipeline/` (đã có file `.env`):

```bash
docker compose up --build --exit-code-from pipeline      # build 2 image, chạy mock-api rồi pipeline
docker compose run --rm pipeline --from 2026-11-12 --report
docker compose down                                      # dọn container, network
```

`--exit-code-from pipeline`: lệnh trả về đúng exit code của pipeline, và tắt mock-api khi pipeline chạy xong.

Kết quả nằm trong `pipeline/output/` trên máy (nhờ `volumes`):

```
output/
├── raw/orders/year=2026/month=11/day=10/orders.jsonl
├── reports/date=2026-11-10/report.json
└── logs/pipeline.log
```

## 🎯 Kết quả mong đợi

Lệnh mặc định của docker compose (`--from 2026-11-10 --to 2026-11-14 --report`):

| Ngày | Kết quả |
|---|---|
| 10/11 | **9 đơn · doanh thu 2.909.000 · 7 khách** |
| 11/11 | **6 đơn · doanh thu 1.718.000 · 4 khách** |
| 12/11 | 50.000 đơn thô, ngày sale lớn — 36.263 đơn · 30.848.650.000 |
| 13/11 | log có `WARNING` retry (API chập chờn) nhưng vẫn thành công |
| 14/11 | `ERROR … PayloadError` (API đổi cấu trúc) — các ngày khác vẫn chạy |

Dòng cuối: `Job xong: 4/5 ngày thành công, lỗi: ['2026-11-14']`, **exit code 1**.

Exit code: `0` mọi ngày thành công · `1` có ngày lỗi, hoặc sai cấu hình / API key · `2` sai tham số.

## 🆘 Lỗi hay gặp

| Hiện tượng | Cách xử lý |
|---|---|
| `ConfigError: Thiếu biến môi trường ORDERS_API_KEY` | chưa tạo `pipeline/.env` từ `.env.example` |
| `AuthError (HTTP 401)` khi chạy trên máy | `ORDERS_API_KEY` trong `.env` phải là `de-k33-secret` |
| Container pipeline: `không kết nối được tới http://127.0.0.1:8000` | trong Docker, `127.0.0.1` là chính container pipeline → dùng tên service (TODO C11) |
| `Address already in use` / cổng 8000 bận | đang có mock API khác chạy (terminal khác, bài 33, bài 34) → tắt đi |
| `Cannot connect to the Docker daemon` | chưa mở Docker Desktop |
| Chạy xong không thấy thư mục `output/` | thiếu `volumes` (TODO C12) — file nằm trong container đã bị xóa |
