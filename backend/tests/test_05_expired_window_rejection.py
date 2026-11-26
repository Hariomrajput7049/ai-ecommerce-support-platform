import pytest
from fastapi.testclient import TestClient
from backend.app.models.models import Refund, AuditEvent


def test_05_expired_window_rejection(client: TestClient, customer1_headers, db_session):
    """
    Scenario 5: Expired window -> rejected with clear reason and interaction recorded.
    """
    # Order 2: Clothing, delivered 30 days ago (window 14 days)
    ticket_payload = {
        "category": "Clothing",
        "subject": "Return dress",
        "description": "I would like to return the dress from Order #2.",
        "order_id": 2
    }
    create_res = client.post("/tickets", json=ticket_payload, headers=customer1_headers)
    assert create_res.status_code == 201
    ticket_id = create_res.json()["id"]

    # Customer attempts to request refund for expired order
    msg_res = client.post(
        f"/tickets/{ticket_id}/messages",
        json={"content": "Please process refund for order #2."},
        headers=customer1_headers
    )
    assert msg_res.status_code == 201
    messages = msg_res.json()
    last_agent_msg = [m for m in messages if m["sender_type"] == "agent"][-1]

    # Verify response contains clear reason about expired return window
    assert "return window expired" in last_agent_msg["content"].lower() or "expired" in last_agent_msg["content"].lower()

    # Verify no refund was issued in DB
    refunds = db_session.query(Refund).filter(Refund.order_id == 2).all()
    assert len(refunds) == 0

    # Verify audit event was recorded for rejection
    audit = db_session.query(AuditEvent).filter(
        AuditEvent.entity_type == "order",
        AuditEvent.entity_id == 2,
        AuditEvent.action == "refund_rejected"
    ).first()
    assert audit is not None
