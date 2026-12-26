FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY order_pipeline/ order_pipeline/

ENTRYPOINT ["python", "-m", "order_pipeline"]
CMD ["--from", "2026-11-10", "--report"]