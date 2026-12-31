FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml README.md ./
COPY pr_guard ./pr_guard
RUN pip install --no-cache-dir .

EXPOSE 8080
CMD ["uvicorn", "pr_guard.app:app", "--host", "0.0.0.0", "--port", "8080"]
