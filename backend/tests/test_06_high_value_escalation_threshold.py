import pytest
from fastapi.testclient import TestClient
from backend.app.models.models import Refund, Escalation, Ticket
from backend.app.models.enums import TicketStatus, EscalationDecision


def test_06_high_value_escalation_threshold(client: TestClient, customer1_headers, db_session):
    """
    Scenario 6: Amount > ₹5,000 -> escalation created, refund not auto-executed.
    """
    # Order 3: ₹24,999 (> ₹5,000 threshold)
    ticket_payload = {
        "category": "Electronics",
        "subject": "TV Screen flicker issue",
        "description": "Smart TV screen flickers continuously.",
        "order_id": 3
    }
    create_res = client.post("/tickets", json=ticket_payload, headers=customer1_headers)
    assert create_res.status_code == 201
    ticket_id = create_res.json()["id"]

    msg_res = client.post(
        f"/tickets/{ticket_id}/messages",
        json={"content": "Please issue a full refund for my TV in order #3."},
        headers=customer1_headers
    )
    assert msg_res.status_code == 201
    messages = msg_res.json()
    last_agent_msg = [m for m in messages if m["sender_type"] == "agent"][-1]

    # Verify agent informed user of escalation due to exceeding threshold
    assert "escalat" in last_agent_msg["content"].lower()

    # Verify NO refund record was created
    refunds = db_session.query(Refund).filter(Refund.order_id == 3).all()
    assert len(refunds) == 0

    # Verify Escalation record was created in database
    escalation = db_session.query(Escalation).filter(Escalation.ticket_id == ticket_id).first()
    assert escalation is not None
    assert escalation.decision == EscalationDecision.PENDING
    assert "24999" in escalation.summary

    # Verify Ticket status is ESCALATED
    ticket = db_session.query(Ticket).filter(Ticket.id == ticket_id).first()
    assert ticket.status == TicketStatus.ESCALATED
