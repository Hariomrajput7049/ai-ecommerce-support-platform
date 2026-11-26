import pytest
from fastapi.testclient import TestClient


def test_02_ticket_creation_and_conversation_persistence(client: TestClient, customer1_headers):
    """
    Scenario 2: Ticket creation + conversation saved and retrievable by owner.
    """
    # 1. Create a ticket
    ticket_payload = {
        "category": "Electronics",
        "subject": "Earbuds sound issue",
        "description": "Left earbud has low volume and cuts out intermittently.",
        "order_id": 1
    }
    create_res = client.post("/tickets", json=ticket_payload, headers=customer1_headers)
    assert create_res.status_code == 201
    ticket_data = create_res.json()
    ticket_id = ticket_data["id"]
    assert ticket_data["subject"] == "Earbuds sound issue"
    assert ticket_data["order_id"] == 1

    # 2. Add customer follow-up message (triggers AI support agent)
    msg_payload = {"content": "Can you check if this can be replaced or refunded?"}
    msg_res = client.post(f"/tickets/{ticket_id}/messages", json=msg_payload, headers=customer1_headers)
    assert msg_res.status_code == 201
    messages = msg_res.json()
    # Messages should include: initial description, customer follow-up, and AI agent response
    assert len(messages) >= 2

    # 3. Verify conversation history is saved and retrievable later by owner
    get_res = client.get(f"/tickets/{ticket_id}", headers=customer1_headers)
    assert get_res.status_code == 200
    detail = get_res.json()
    assert detail["id"] == ticket_id
    assert len(detail["messages"]) >= 2
    assert any(m["content"] == "Left earbud has low volume and cuts out intermittently." for m in detail["messages"])


def test_02_link_order_to_ticket(client: TestClient, customer1_headers):
    """
    Verify customer can link their order to an existing ticket,
    cannot link another customer's order (404),
    and linking order immediately triggers AI response analyzing the order.
    """
    # 1. Create a ticket without an order
    ticket_payload = {
        "category": "Books",
        "subject": "Sample question paper book pages torn",
        "description": "I ordered sample question paper book some of its pages are torn.",
        "order_id": None
    }
    create_res = client.post("/tickets", json=ticket_payload, headers=customer1_headers)
    assert create_res.status_code == 201
    ticket_id = create_res.json()["id"]

    # 2. Attempt to link another customer's order (Order #5 belongs to customer2) -> 404
    link_forbidden = client.patch(
        f"/tickets/{ticket_id}/link-order",
        json={"order_id": 5},
        headers=customer1_headers
    )
    assert link_forbidden.status_code == 404

    # 3. Link own order (Order #1) -> 200 and AI replies with order breakdown
    link_res = client.patch(
        f"/tickets/{ticket_id}/link-order",
        json={"order_id": 1},
        headers=customer1_headers
    )
    assert link_res.status_code == 200
    ticket_data = link_res.json()
    assert ticket_data["order_id"] == 1
    assert ticket_data["order"] is not None
    assert ticket_data["order"]["id"] == 1

    # Verify conversation has AI agent response with order details
    msgs_res = client.get(f"/tickets/{ticket_id}/messages", headers=customer1_headers)
    assert msgs_res.status_code == 200
    msgs = msgs_res.json()
    agent_msgs = [m for m in msgs if m["sender_type"] == "agent"]
    assert len(agent_msgs) >= 1
    last_agent = agent_msgs[-1]["content"]
    assert "order details" in last_agent.lower() or "order #1" in last_agent.lower() or "wireless bluetooth earbuds" in last_agent.lower()
