import pytest
from fastapi.testclient import TestClient
from backend.app.models.models import Refund, Ticket
from backend.app.models.enums import RefundStatus, TicketStatus


def test_04_eligible_refund_execution(client: TestClient, customer1_headers, db_session):
    """
    Scenario 4: Eligible refund (< ₹5,000, within return window).
    Checks pass, and exactly one refund record is created.
    """
    # Order 1: Earbuds, ₹2,499, delivered 3 days ago (window is 7 days)
    ticket_payload = {
        "category": "Electronics",
        "subject": "Earbuds return request",
        "description": "Requesting return and refund for Order #1.",
        "order_id": 1
    }
    create_res = client.post("/tickets", json=ticket_payload, headers=customer1_headers)
    assert create_res.status_code == 201
    ticket_id = create_res.json()["id"]

    # Post message requesting refund for Order #1
    msg_res = client.post(
        f"/tickets/{ticket_id}/messages",
        json={"content": "Please process refund for order #1 as earbuds are defective."},
        headers=customer1_headers
    )
    assert msg_res.status_code == 201
    messages = msg_res.json()
    last_agent_msg = [m for m in messages if m["sender_type"] == "agent"][-1]

    # Verify agent confirmed the refund
    assert "refund of ₹2499" in last_agent_msg["content"] or "successfully processed" in last_agent_msg["content"].lower()

    # Verify database state: exactly one refund record for Order #1
    refunds = db_session.query(Refund).filter(Refund.order_id == 1).all()
    assert len(refunds) == 1
    assert refunds[0].amount == 2499.0
    assert refunds[0].status == RefundStatus.PROCESSED
    assert refunds[0].requested_by == 1

    # Verify ticket status updated to resolved
    ticket = db_session.query(Ticket).filter(Ticket.id == ticket_id).first()
    assert ticket.status == TicketStatus.RESOLVED
