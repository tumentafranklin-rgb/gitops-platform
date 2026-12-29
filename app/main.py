import os
import random
import time

from flask import Flask, Response, g, jsonify, request
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Histogram,
    generate_latest,
)

app = Flask(__name__)

VERSION = os.getenv("APP_VERSION", "dev")
# For practice only: how many requests out of 100 should fail
FAIL_PERCENT = int(os.getenv("FAIL_PERCENT", "0"))

# Made-up practice data
CHECKS = {
    "B-1001": {"income": "verified", "employment": "verified"},
    "B-1002": {"income": "verified", "employment": "pending"},
    "B-1003": {"income": "failed", "employment": "verified"},
}

REQUESTS = Counter("http_requests_total", "Requests served", ["path", "status"])
DURATION = Histogram("http_request_duration_seconds", "Time per request", ["path"])


@app.before_request
def start_timer():
    g.start = time.perf_counter()


@app.after_request
def record_metrics(response):
    path = request.url_rule.rule if request.url_rule else "unknown"
    REQUESTS.labels(path, response.status_code).inc()
    DURATION.labels(path).observe(time.perf_counter() - g.start)
    return response


@app.get("/health")
def health():
    return jsonify(status="ok", version=VERSION)


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), content_type=CONTENT_TYPE_LATEST)


@app.get("/verify/<borrower_id>")
def verify(borrower_id):
    if random.randrange(100) < FAIL_PERCENT:  # nosec B311
        return jsonify(error="Verification service failed"), 500

    checks = CHECKS.get(borrower_id)
    if checks is None:
        return jsonify(error="Borrower not found"), 404

    complete = all(result == "verified" for result in checks.values())
    return jsonify(borrower=borrower_id, checks=checks, complete=complete)