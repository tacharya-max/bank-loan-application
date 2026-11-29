
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Create a non-root user
RUN useradd --create-home appuser \
    && mkdir -p /tmp/prometheus-multiproc \
    && chown -R appuser:appuser /app /tmp/prometheus-multiproc

USER appuser

EXPOSE 8000

CMD ["sh", "-c", "rm -f /tmp/prometheus-multiproc/* && exec gunicorn main:app --config gunicorn.conf.py --worker-class uvicorn_worker.UvicornWorker --workers 2 --bind 0.0.0.0:8000"]
