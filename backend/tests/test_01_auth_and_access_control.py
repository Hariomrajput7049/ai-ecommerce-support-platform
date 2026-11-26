import pytest
from fastapi.testclient import TestClient


def test_01_unauthenticated_requests_return_401(client: TestClient):
    """
    Scenario 1a: Unauthenticated access to protected endpoints must return 401.
    """
    res_orders = client.get("/orders")
    assert res_orders.status_code == 401
    assert res_orders.json()["error"]["code"] == "UNAUTHORIZED"

    res_tickets = client.get("/tickets")
    assert res_tickets.status_code == 401
    assert res_tickets.json()["error"]["code"] == "UNAUTHORIZED"

    res_staff = client.get("/users/staff")
    assert res_staff.status_code == 401


def test_01_customer_cannot_read_another_customers_order(client: TestClient, customer1_headers):
    """
    Scenario 1b: Customer 1 cannot access Customer 2's Order #5.
    Must return 404 (not 403) to prevent resource enumeration.
    """
    res = client.get("/orders/5", headers=customer1_headers)
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "NOT_FOUND"


def test_01_customer_cannot_read_another_customers_ticket(client: TestClient, customer2_headers):
    """
    Scenario 1c: Customer 2 cannot access Customer 1's Ticket #4.
    Must return 404 (not 403).
    """
    res = client.get("/tickets/4", headers=customer2_headers)
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "NOT_FOUND"


def test_01_staff_and_admin_have_authorized_access(client: TestClient, agent_headers, admin_headers):
    """
    Scenario 1d: Agent and Admin roles can access staff endpoints and view orders across customers.
    """
    res_agent = client.get("/orders/5", headers=agent_headers)
    assert res_agent.status_code == 200
    assert res_agent.json()["id"] == 5

    res_admin = client.get("/users/staff", headers=admin_headers)
    assert res_admin.status_code == 200
    assert len(res_admin.json()) >= 2
