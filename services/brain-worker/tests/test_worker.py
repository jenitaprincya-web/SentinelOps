import json
from unittest.mock import MagicMock, patch

import pytest

from worker import process_message_body


def test_process_message_body_success():
    payload = json.dumps({
        "eventId": "evt-sqs-101",
        "serviceName": "orders-api",
        "host": "eks-node-3",
        "cpuUsage": 85.0,
        "memoryUsage": 70.0,
        "latencyMs": 320.0,
        "errorRate": 0.03,
        "status": "degraded",
    })

    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "event_id": "evt-sqs-101",
        "severity": "medium",
        "is_anomaly": False,
    }
    mock_resp.raise_for_status.return_value = None

    with patch("worker.httpx.Client") as mock_client_cls:
        mock_client = mock_client_cls.return_value.__enter__.return_value
        mock_client.post.return_value = mock_resp
        result = process_message_body(payload, "http://brain-api:8000")

    assert result["event_id"] == "evt-sqs-101"
    assert result["severity"] == "medium"


def test_process_message_body_invalid_json():
    with pytest.raises(json.JSONDecodeError):
        process_message_body("{not-json", "http://brain-api:8000")
