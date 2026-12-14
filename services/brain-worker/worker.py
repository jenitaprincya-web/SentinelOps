import json
import logging
import os
import signal
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any, Dict, Optional

import boto3
import httpx
from botocore.exceptions import ClientError
from prometheus_client import Counter, Gauge, Histogram, generate_latest, CONTENT_TYPE_LATEST

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("sentinel-brain-worker")

MESSAGES_CONSUMED = Counter(
    "sentinel_worker_messages_consumed_total",
    "Total SQS telemetry messages processed by Brain Worker",
    ["status"],
)
QUEUE_DEPTH = Gauge(
    "sentinel_worker_sqs_queue_depth",
    "Approximate visible messages in primary SQS telemetry queue",
)
DLQ_COUNT = Gauge(
    "sentinel_worker_sqs_dlq_count",
    "Approximate visible messages in SQS Dead Letter Queue",
)
PROCESSING_LATENCY = Histogram(
    "sentinel_worker_processing_duration_seconds",
    "Time spent processing a single SQS telemetry event",
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)

_running = True


def create_sqs_client() -> Any:
    kwargs: Dict[str, Any] = {
        "region_name": os.getenv("AWS_REGION", "us-east-1"),
    }
    endpoint_url = os.getenv("AWS_ENDPOINT_URL", "").strip()
    if endpoint_url:
        kwargs["endpoint_url"] = endpoint_url
        kwargs["aws_access_key_id"] = os.getenv("AWS_ACCESS_KEY_ID", "test")
        kwargs["aws_secret_access_key"] = os.getenv("AWS_SECRET_ACCESS_KEY", "test")
    return boto3.client("sqs", **kwargs)


def resolve_queue_url(sqs_client: Any, queue_name: str) -> Optional[str]:
    try:
        resp = sqs_client.get_queue_url(QueueName=queue_name)
        return resp["QueueUrl"]
    except ClientError as exc:
        logger.warning("Queue %s not available yet: %s", queue_name, exc)
        return None


def update_queue_metrics(sqs_client: Any, queue_url: str, dlq_url: Optional[str]) -> None:
    try:
        attrs = sqs_client.get_queue_attributes(
            QueueUrl=queue_url,
            AttributeNames=["ApproximateNumberOfMessages"],
        )["Attributes"]
        QUEUE_DEPTH.set(int(attrs.get("ApproximateNumberOfMessages", 0)))
    except Exception as exc:
        logger.debug("Failed to read main queue depth: %s", exc)

    if dlq_url:
        try:
            dlq_attrs = sqs_client.get_queue_attributes(
                QueueUrl=dlq_url,
                AttributeNames=["ApproximateNumberOfMessages"],
            )["Attributes"]
            DLQ_COUNT.set(int(dlq_attrs.get("ApproximateNumberOfMessages", 0)))
        except Exception as exc:
            logger.debug("Failed to read DLQ depth: %s", exc)


def process_message_body(body_str: str, brain_api_url: str) -> Dict[str, Any]:
    start = time.perf_counter()
    payload = json.loads(body_str)
    req_data = {
        "event_id": payload.get("eventId", payload.get("event_id", "evt-unknown")),
        "service_name": payload.get("serviceName", payload.get("service_name", "unknown")),
        "host": payload.get("host", "unknown"),
        "cpu_usage": float(payload.get("cpuUsage", payload.get("cpu_usage", 0.0))),
        "memory_usage": float(payload.get("memoryUsage", payload.get("memory_usage", 0.0))),
        "latency_ms": float(payload.get("latencyMs", payload.get("latency_ms", 0.0))),
        "error_rate": float(payload.get("errorRate", payload.get("error_rate", 0.0))),
        "status": payload.get("status", "ok"),
    }
    try:
        with httpx.Client(timeout=5.0) as client:
            resp = client.post(f"{brain_api_url.rstrip('/')}/api/v1/analyze", json=req_data)
            resp.raise_for_status()
            MESSAGES_CONSUMED.labels(status="success").inc()
            return resp.json()
    except Exception:
        MESSAGES_CONSUMED.labels(status="error").inc()
        raise
    finally:
        PROCESSING_LATENCY.observe(time.perf_counter() - start)


class HealthAndMetricsHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path == "/health":
            body = json.dumps({"service": "sentinel-brain-worker", "status": "UP"}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/metrics":
            output = generate_latest()
            self.send_response(200)
            self.send_header("Content-Type", CONTENT_TYPE_LATEST)
            self.send_header("Content-Length", str(len(output)))
            self.end_headers()
            self.wfile.write(output)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format: str, *args: Any) -> None:
        return


def start_http_server(port: int) -> HTTPServer:
    server = HTTPServer(("0.0.0.0", port), HealthAndMetricsHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    logger.info("Worker health & metrics server listening on :%d", port)
    return server


def main() -> None:
    global _running

    def handle_sig(signum: int, frame: Any) -> None:
        global _running
        logger.info("Received signal %s, shutting down gracefully...", signum)
        _running = False

    signal.signal(signal.SIGTERM, handle_sig)
    signal.signal(signal.SIGINT, handle_sig)

    metrics_port = int(os.getenv("WORKER_METRICS_PORT", "9102"))
    poll_interval = float(os.getenv("WORKER_POLL_INTERVAL_SECONDS", "2"))
    queue_name = os.getenv("SQS_TELEMETRY_QUEUE_NAME", "sentinel-telemetry-queue")
    dlq_name = os.getenv("SQS_TELEMETRY_DLQ_NAME", "sentinel-telemetry-dlq")
    brain_api_url = os.getenv("BRAIN_API_URL", "http://brain-api:8000")

    http_server = start_http_server(metrics_port)
    sqs_client = create_sqs_client()

    while _running:
        queue_url = resolve_queue_url(sqs_client, queue_name)
        dlq_url = resolve_queue_url(sqs_client, dlq_name)

        if not queue_url:
            time.sleep(poll_interval)
            continue

        update_queue_metrics(sqs_client, queue_url, dlq_url)

        try:
            resp = sqs_client.receive_message(
                QueueUrl=queue_url,
                MaxNumberOfMessages=10,
                WaitTimeSeconds=2,
            )
            messages = resp.get("Messages", [])
            for msg in messages:
                try:
                    analysis = process_message_body(msg["Body"], brain_api_url)
                    logger.info(
                        "Processed SQS event %s -> severity=%s anomaly=%s",
                        analysis.get("event_id"),
                        analysis.get("severity"),
                        analysis.get("is_anomaly"),
                    )
                    sqs_client.delete_message(
                        QueueUrl=queue_url,
                        ReceiptHandle=msg["ReceiptHandle"],
                    )
                except Exception as exc:
                    logger.error("Failed to process SQS message %s: %s", msg.get("MessageId"), exc)
        except Exception as exc:
            logger.warning("SQS polling cycle error: %s", exc)
            time.sleep(poll_interval)

    http_server.shutdown()


if __name__ == "__main__":
    main()
