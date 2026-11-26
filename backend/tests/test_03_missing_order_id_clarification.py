import pytest
from fastapi.testclient import TestClient
from backend.app.models.models import Refund


def test_03_missing_order_id_clarification(client: TestClient, customer1_headers, db_session):
    """
    Scenario 3: Missing order ID -> agent asks for clarification, no refund executed.
    """
    initial_refunds_count = db_session.query(Refund).count()

    # 1. Create a ticket without order_id
    ticket_payload = {
        "category": "General",
        "subject": "I want a refund for my purchase",
        "description": "I would like to get a refund for my order please.",
        "order_id": None
    }
    create_res = client.post("/tickets", json=ticket_payload, headers=customer1_headers)
    assert create_res.status_code == 201
    ticket_id = create_res.json()["id"]

    # 2. Customer asks for refund without specifying an order number
    msg_res = client.post(
        f"/tickets/{ticket_id}/messages",
        json={"content": "Please process my refund immediately!"},
        headers=customer1_headers
    )
    assert msg_res.status_code == 201
    messages = msg_res.json()
    last_agent_msg = [m for m in messages if m["sender_type"] == "agent"][-1]

    # Verify agent asked for the Order ID
    assert "order id" in last_agent_msg["content"].lower() or "order number" in last_agent_msg["content"].lower()

    # Verify NO refund record was created
    new_refunds_count = db_session.query(Refund).count()
    assert new_refunds_count == initial_refunds_count
