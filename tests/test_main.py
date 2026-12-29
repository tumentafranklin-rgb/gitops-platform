from app import main

client = main.app.test_client()


def test_health_is_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_complete_borrower():
    response = client.get("/verify/B-1001")
    assert response.status_code == 200
    assert response.get_json()["complete"] is True


def test_pending_borrower_is_not_complete():
    response = client.get("/verify/B-1002")
    assert response.get_json()["complete"] is False


def test_unknown_borrower():
    response = client.get("/verify/B-9999")
    assert response.status_code == 404


def test_failure_switch(monkeypatch):
    monkeypatch.setattr(main, "FAIL_PERCENT", 100)
    response = client.get("/verify/B-1001")
    assert response.status_code == 500


def test_metrics_count_requests():
    client.get("/verify/B-1001")
    text = client.get("/metrics").get_data(as_text=True)
    assert 'http_requests_total{path="/verify/<borrower_id>",status="200"}' in text