FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PR_GUARD_DATABASE_PATH=/data/pr_guard.sqlite

COPY pyproject.toml README.md ./
COPY pr_guard ./pr_guard

RUN pip install --no-cache-dir . && mkdir -p /data

EXPOSE 8000
CMD ["uvicorn", "pr_guard.app:app", "--host", "0.0.0.0", "--port", "8000"]
