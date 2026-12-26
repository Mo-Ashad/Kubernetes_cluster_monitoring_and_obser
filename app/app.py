"""Containerized Flask application instrumented with Prometheus metrics."""

import math
import os
import platform
import socket
import time

from flask import Flask, Response, jsonify, render_template, request
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    Info,
    generate_latest,
)

APP_NAME = os.getenv("APP_NAME", "k8s-monitored-app")
APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
APP_ENV = os.getenv("APP_ENV", "kubernetes")
START_TIME = time.time()

app = Flask(__name__)

# --- Prometheus Metrics ---
REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total number of HTTP requests received",
    ["method", "endpoint", "status"],
)
REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "endpoint"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)
REQUESTS_IN_PROGRESS = Gauge(
    "http_requests_in_progress",
    "Number of HTTP requests currently being processed",
)
APP_UPTIME = Gauge(
    "app_uptime_seconds",
    "Application uptime in seconds",
)
APP_HEALTH = Gauge(
    "app_health_status",
    "Application health status (1 = healthy, 0 = unhealthy)",
)
APP_INFO = Info(
    "app_build",
    "Static application build and runtime metadata",
)

APP_INFO.info(
    {
        "name": APP_NAME,
        "version": APP_VERSION,
        "environment": APP_ENV,
        "hostname": socket.gethostname(),
    }
)
APP_HEALTH.set(1)

ITEMS = [
    {"id": 1, "name": "API Gateway", "status": "operational"},
    {"id": 2, "name": "Metrics Exporter", "status": "operational"},
    {"id": 3, "name": "Order Worker", "status": "operational"},
]


@app.before_request
def _before_request():
    request._start_time = time.perf_counter()
    if request.path != "/metrics":
        REQUESTS_IN_PROGRESS.inc()


@app.after_request
def _after_request(response):
    if request.path != "/metrics":
        duration = time.perf_counter() - getattr(request, "_start_time", time.perf_counter())
        endpoint = request.url_rule.rule if request.url_rule else "unknown"
        REQUEST_COUNT.labels(
            method=request.method,
            endpoint=endpoint,
            status=str(response.status_code),
        ).inc()
        REQUEST_LATENCY.labels(method=request.method, endpoint=endpoint).observe(duration)
        REQUESTS_IN_PROGRESS.dec()
    return response


@app.route("/")
def index():
    uptime = round(time.time() - START_TIME, 1)
    return render_template(
        "index.html",
        app_name=APP_NAME,
        version=APP_VERSION,
        environment=APP_ENV,
        hostname=socket.gethostname(),
        uptime=uptime,
    )


@app.route("/health")
def health():
    """Kubernetes liveness probe endpoint."""
    return jsonify(
        {
            "status": "healthy",
            "service": APP_NAME,
            "hostname": socket.gethostname(),
            "uptime_seconds": round(time.time() - START_TIME, 2),
        }
    ), 200


@app.route("/ready")
def ready():
    """Kubernetes readiness probe endpoint."""
    return jsonify({"status": "ready", "service": APP_NAME}), 200


@app.route("/api/info")
def api_info():
    """Return runtime metadata about the running pod/container."""
    return jsonify(
        {
            "name": APP_NAME,
            "version": APP_VERSION,
            "environment": APP_ENV,
            "hostname": socket.gethostname(),
            "python_version": platform.python_version(),
            "uptime_seconds": round(time.time() - START_TIME, 2),
        }
    ), 200


@app.route("/api/items")
def api_items():
    """Sample API endpoint returning monitored service items."""
    return jsonify({"count": len(ITEMS), "items": ITEMS}), 200


@app.route("/api/load")
def api_load():
    """Bounded CPU load simulator to visualize spikes in Prometheus/Grafana."""
    try:
        duration_ms = int(request.args.get("ms", 150))
    except ValueError:
        return jsonify({"error": "Invalid 'ms' parameter; expected integer."}), 400

    duration_ms = max(10, min(duration_ms, 2000))
    end_time = time.perf_counter() + (duration_ms / 1000.0)
    acc = 0.0
    while time.perf_counter() < end_time:
        acc += math.sqrt(12345.6789)

    return jsonify(
        {
            "status": "completed",
            "simulated_cpu_ms": duration_ms,
            "hostname": socket.gethostname(),
            "checksum": round(acc, 2),
        }
    ), 200


@app.route("/api/error")
def api_error():
    """Intentional 500 endpoint for testing error-rate monitoring and alerts."""
    return jsonify(
        {
            "error": "Simulated internal server error",
            "hostname": socket.gethostname(),
        }
    ), 500


@app.route("/metrics")
def metrics():
    """Expose Prometheus-formatted metrics."""
    APP_UPTIME.set(round(time.time() - START_TIME, 2))
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)
