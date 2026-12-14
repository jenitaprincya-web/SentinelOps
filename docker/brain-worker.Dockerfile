# Stage 1: Build virtual environment
FROM python:3.12-slim AS builder
WORKDIR /build

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY services/brain-worker/requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Stage 2: Minimal non-root Python runtime
FROM python:3.12-slim AS runtime
WORKDIR /app

RUN groupadd -g 10001 sentinel && \
    useradd -u 10001 -g sentinel -m -s /usr/sbin/nologin sentinel

COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY services/brain-worker/worker.py ./worker.py
RUN chown -R sentinel:sentinel /app

USER sentinel:sentinel
EXPOSE 9102

HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:9102/health')" || exit 1

CMD ["python", "worker.py"]
