import os
import sys
import pytest
from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from backend.app.core.database import Base, get_db
import backend.app.api.deps as api_deps
from backend.app.core.security import hash_password, create_access_token
from backend.app.main import app
from backend.app.models.models import User, Order, OrderItem, Ticket, Message, Refund, Escalation, AuditEvent
from backend.app.models.enums import UserRole, TicketStatus, TicketPriority, RefundStatus, EscalationDecision, MessageSenderType

TEST_DB_URL = "sqlite:///:memory:"

test_engine = create_engine(
    TEST_DB_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(scope="function")
def db_session():
    Base.metadata.create_all(bind=test_engine)
    session = TestingSessionLocal()

    # Populate seed data for tests
    now = datetime.now(timezone.utc)
    pwd = hash_password("Password123!")

    c1 = User(id=1, name="Aarav Sharma", email="customer1@example.com", password_hash=pwd, role=UserRole.CUSTOMER, created_at=now)
    c2 = User(id=2, name="Priya Patel", email="customer2@example.com", password_hash=pwd, role=UserRole.CUSTOMER, created_at=now)
    ag = User(id=3, name="Rohan Verma", email="agent@example.com", password_hash=pwd, role=UserRole.AGENT, created_at=now)
    ad = User(id=4, name="Aditi Rao", email="admin@example.com", password_hash=pwd, role=UserRole.ADMIN, created_at=now)
    session.add_all([c1, c2, ag, ad])
    session.commit()

    # Order 1: Eligible (< 5000, 3 days ago, electronics)
    o1 = Order(id=1, customer_id=1, status="delivered", delivery_date=now - timedelta(days=3), total_amount=2499.0, created_at=now - timedelta(days=7))
    session.add(o1)
    session.flush()
    i1 = OrderItem(id=1, order_id=1, name="Wireless Bluetooth Earbuds", category="Electronics", price=2499.0, qty=1)
    session.add(i1)

    # Order 2: Expired (> 14 days for clothing)
    o2 = Order(id=2, customer_id=1, status="delivered", delivery_date=now - timedelta(days=30), total_amount=1800.0, created_at=now - timedelta(days=35))
    session.add(o2)
    session.flush()
    i2 = OrderItem(id=2, order_id=2, name="Cotton Summer Floral Dress", category="Clothing", price=1800.0, qty=1)
    session.add(i2)

    # Order 3: High value (> 5000, 2 days ago)
    o3 = Order(id=3, customer_id=1, status="delivered", delivery_date=now - timedelta(days=2), total_amount=24999.0, created_at=now - timedelta(days=5))
    session.add(o3)
    session.flush()
    i3 = OrderItem(id=3, order_id=3, name="4K Ultra HD Smart LED TV", category="Electronics", price=24999.0, qty=1)
    session.add(i3)

    # Order 4: Already refunded
    o4 = Order(id=4, customer_id=1, status="delivered", delivery_date=now - timedelta(days=4), total_amount=3200.0, created_at=now - timedelta(days=8))
    session.add(o4)
    session.flush()
    i4 = OrderItem(id=4, order_id=4, name="Ceramic Dinner Set", category="Home & Kitchen", price=3200.0, qty=1)
    session.add(i4)

    # Ticket & Refund for Order 4
    t4 = Ticket(id=4, customer_id=1, order_id=4, subject="Refund for Dinner Set", description="Chipped plates", category="Home & Kitchen", status=TicketStatus.RESOLVED, priority=TicketPriority.MEDIUM, created_at=now - timedelta(days=2))
    session.add(t4)
    session.flush()

    import hashlib
    key_seed = hashlib.sha256("4_4_3200.00".encode("utf-8")).hexdigest()
    ref4 = Refund(id=1, order_id=4, ticket_id=4, amount=3200.0, reason="Chipped plates", status=RefundStatus.PROCESSED, requested_by=1, reviewed_by=3, idempotency_key=key_seed, created_at=now - timedelta(days=2))
    session.add(ref4)

    # Order 5: Belongs to Customer 2 (Other customer)
    o5 = Order(id=5, customer_id=2, status="delivered", delivery_date=now - timedelta(days=1), total_amount=1200.0, created_at=now - timedelta(days=3))
    session.add(o5)
    session.flush()
    i5 = OrderItem(id=5, order_id=5, name="Clean Architecture", category="Books", price=1200.0, qty=1)
    session.add(i5)

    session.commit()

    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=test_engine)


@pytest.fixture(scope="function")
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[api_deps.get_db] = override_get_db
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def customer1_headers():
    token = create_access_token(data={"sub": "1", "role": "customer", "email": "customer1@example.com"})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def customer2_headers():
    token = create_access_token(data={"sub": "2", "role": "customer", "email": "customer2@example.com"})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def agent_headers():
    token = create_access_token(data={"sub": "3", "role": "agent", "email": "agent@example.com"})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_headers():
    token = create_access_token(data={"sub": "4", "role": "admin", "email": "admin@example.com"})
    return {"Authorization": f"Bearer {token}"}
