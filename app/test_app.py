"""Unit tests for the monitored Flask application."""

import pytest

from app import app


@pytest.fixture()
def client():
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def test_index_returns_html(client):
    res = client.get("/")
    assert res.status_code == 200
    assert b"Healthy" in res.data
    assert b"/metrics" in res.data


def test_health_endpoint(client):
    res = client.get("/health")
    assert res.status_code == 200
    data = res.get_json()
    assert data["status"] == "healthy"
    assert "hostname" in data
    assert "uptime_seconds" in data


def test_ready_endpoint(client):
    res = client.get("/ready")
    assert res.status_code == 200
    assert res.get_json()["status"] == "ready"


def test_api_info_endpoint(client):
    res = client.get("/api/info")
    assert res.status_code == 200
    data = res.get_json()
    assert "version" in data
    assert "python_version" in data


def test_api_items_endpoint(client):
    res = client.get("/api/items")
    assert res.status_code == 200
    data = res.get_json()
    assert data["count"] == len(data["items"])
    assert data["count"] > 0


def test_api_load_endpoint(client):
    res = client.get("/api/load?ms=20")
    assert res.status_code == 200
    data = res.get_json()
    assert data["status"] == "completed"
    assert data["simulated_cpu_ms"] == 20


def test_api_load_invalid_param(client):
    res = client.get("/api/load?ms=abc")
    assert res.status_code == 400


def test_api_error_endpoint(client):
    res = client.get("/api/error")
    assert res.status_code == 500
    assert "error" in res.get_json()


def test_metrics_endpoint_exposes_prometheus_metrics(client):
    # Generate a couple of requests first so counters are populated.
    client.get("/health")
    client.get("/api/error")

    res = client.get("/metrics")
    assert res.status_code == 200
    assert "text/plain" in res.content_type

    body = res.get_data(as_text=True)
    assert "http_requests_total" in body
    assert "http_request_duration_seconds" in body
    assert "app_uptime_seconds" in body
    assert "app_health_status 1.0" in body
