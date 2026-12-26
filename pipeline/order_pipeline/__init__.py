"""
Package order_pipeline — job kéo đơn hàng từ Orders API, ghi data lake, tính báo cáo.

Chạy:  python -m order_pipeline --from 2026-11-10 --to 2026-11-14 --report

    order_pipeline/
    ├── __main__.py        điểm vào khi chạy `python -m order_pipeline`
    ├── cli.py             đọc tham số, chạy từng ngày, quyết định exit code
    ├── config/            CẤU HÌNH — đọc .env / biến môi trường → Settings
    ├── common/            DÙNG CHUNG — exception, logging, xử lý ngày
    ├── clients/           GỌI HỆ THỐNG NGOÀI — Orders API (retry, generator)
    ├── storage/           ĐỌC / GHI FILE — JSON Lines, quy ước đường dẫn
    ├── transforms/        BIẾN ĐỔI DỮ LIỆU — bóc tách, làm sạch, lọc trùng, tổng hợp
    └── jobs/              GHÉP CÁC BƯỚC — ingest 1 ngày, báo cáo 1 ngày

Chiều phụ thuộc đi một hướng:  cli → jobs → clients / storage / transforms → config / common.
"""
