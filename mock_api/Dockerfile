# Image cho Mock Orders API — đã viết sẵn, KHÔNG cần sửa.
#
#   docker build -t mock-orders-api .        (đứng trong thư mục mock_api/)
#   docker run --rm -p 8000:8000 mock-orders-api
#
FROM python:3.11-slim

# In log ra ngay (không giữ trong bộ đệm) để `docker logs` thấy được
ENV PYTHONUNBUFFERED=1 \
    MOCK_API_KEY=de-k33-secret

WORKDIR /app

# Server chỉ dùng thư viện chuẩn của Python → không cần pip install
COPY server.py .
COPY data/ data/

EXPOSE 8000

# Docker tự gọi /health mỗi 5 giây; trả lời được thì container ở trạng thái "healthy"
HEALTHCHECK --interval=5s --timeout=3s --start-period=3s --retries=5 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"

# --host 0.0.0.0: nhận kết nối từ ngoài container (mặc định 127.0.0.1 chỉ nhận từ bên trong)
CMD ["python", "server.py", "--host", "0.0.0.0", "--port", "8000"]
