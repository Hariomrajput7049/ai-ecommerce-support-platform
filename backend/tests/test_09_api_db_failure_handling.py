import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient


def test_09_backend_returns_error_on_db_failure(client: TestClient, customer1_headers):
    """
    Scenario 9: Simulated DB/API failure -> backend returns error response and does not report false success.
    """
    with patch("sqlalchemy.orm.Query.all", side_effect=Exception("Database connection timeout")):
        res = client.get("/orders", headers=customer1_headers)
        assert res.status_code == 500
        data = res.json()
        assert "error" in data
        assert data["error"]["code"] == "INTERNAL_SERVER_ERROR"
        assert "error occurred" in data["error"]["message"].lower()


def test_09_refund_never_claims_success_on_failure(client: TestClient, customer1_headers):
    """
    Scenario 9b: If RefundService encounters an unexpected exception, it fails safely with an error status.
    """
    with patch("backend.app.services.refund_service.SimulatedPaymentService.process_payout", side_effect=RuntimeError("Payment gateway down")):
        res = client.post(
            "/refunds",
            json={"order_id": 1, "ticket_id": 4, "amount": 500.0, "reason": "Test failure"},
            headers=customer1_headers
        )
        assert res.status_code in [400, 500]
        data = res.json()
        assert "error" in data
