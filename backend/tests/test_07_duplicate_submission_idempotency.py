import pytest
from fastapi.testclient import TestClient
from backend.app.models.models import Refund


def test_07_duplicate_submission_idempotency(client: TestClient, customer1_headers, db_session):
    """
    Scenario 7: Duplicate submission -> still exactly one refund record due to idempotency.
    """
    ticket_payload = {
        "category": "Electronics",
        "subject": "Earbuds return",
        "description": "Defective earbuds for Order #1.",
        "order_id": 1
    }
    create_res = client.post("/tickets", json=ticket_payload, headers=customer1_headers)
    assert create_res.status_code == 201
    ticket_id = create_res.json()["id"]

    # 1. First refund request
    refund_payload = {
        "order_id": 1,
        "ticket_id": ticket_id,
        "amount": 2499.0,
        "reason": "Defective sound"
    }
    res1 = client.post("/refunds", json=refund_payload, headers=customer1_headers)
    assert res1.status_code == 201
    refund_data1 = res1.json()

    # 2. Duplicate retry with same payload
    res2 = client.post("/refunds", json=refund_payload, headers=customer1_headers)
    assert res2.status_code == 201
    refund_data2 = res2.json()

    # Both must reference the exact same refund ID and idempotency key
    assert refund_data1["id"] == refund_data2["id"]
    assert refund_data1["idempotency_key"] == refund_data2["idempotency_key"]

    # Verify database has exactly ONE refund record for order 1
    refunds = db_session.query(Refund).filter(Refund.order_id == 1).all()
    assert len(refunds) == 1
