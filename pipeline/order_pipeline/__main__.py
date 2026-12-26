"""
Cho phép chạy package như một chương trình:

    python -m order_pipeline --from 2026-11-10 --to 2026-11-14

Python tìm file `__main__.py` trong package và chạy nó. File này chỉ gọi `cli.main()`
và trả exit code cho hệ điều hành (Docker, Airflow đọc exit code này).
"""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
