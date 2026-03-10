FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY core/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
COPY core /app/core
COPY data /app/data
EXPOSE 8000
CMD ["uvicorn", "core.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
