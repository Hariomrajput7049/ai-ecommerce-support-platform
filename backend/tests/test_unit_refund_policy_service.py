import pytest
from datetime import datetime, timedelta, timezone
from backend.app.services.refund_policy_service import RefundPolicyService
from backend.app.models.enums import RefundEligibilityStatus
from backend.app.models.models import Order, OrderItem


def test_unit_refund_policy_evaluation_scenarios(db_session):
    """
    Unit tests for RefundPolicyService.evaluate:
    - ELIGIBLE (< ₹5,000, within window)
    - WINDOW_EXPIRED
    - NEEDS_ESCALATION (> ₹5,000)
    - ALREADY_REFUNDED
    - INVALID_AMOUNT
    - NOT_FOUND_OR_FORBIDDEN
    """
    # 1. NOT_FOUND_OR_FORBIDDEN (order belongs to Customer 2, but evaluating for Customer 1)
    status, msg = RefundPolicyService.evaluate(db_session, customer_id=1, order_id=5, amount=100.0)
    assert status == RefundEligibilityStatus.NOT_FOUND_OR_FORBIDDEN

    # 2. INVALID_AMOUNT (negative or zero)
    status, msg = RefundPolicyService.evaluate(db_session, customer_id=1, order_id=1, amount=-50.0)
    assert status == RefundEligibilityStatus.INVALID_AMOUNT

    # 3. ALREADY_REFUNDED (Order 4 was already fully refunded in seed)
    status, msg = RefundPolicyService.evaluate(db_session, customer_id=1, order_id=4, amount=500.0)
    assert status == RefundEligibilityStatus.ALREADY_REFUNDED

    # 4. WINDOW_EXPIRED (Order 2 clothing delivered 30 days ago, window 14 days)
    status, msg = RefundPolicyService.evaluate(db_session, customer_id=1, order_id=2, amount=1800.0)
    assert status == RefundEligibilityStatus.WINDOW_EXPIRED

    # 5. NEEDS_ESCALATION (Order 3 electronics TV ₹24,999 > ₹5,000)
    status, msg = RefundPolicyService.evaluate(db_session, customer_id=1, order_id=3, amount=24999.0)
    assert status == RefundEligibilityStatus.NEEDS_ESCALATION

    # 6. ELIGIBLE (Order 1 earbuds ₹2,499 delivered 3 days ago < ₹5,000)
    status, msg = RefundPolicyService.evaluate(db_session, customer_id=1, order_id=1, amount=2499.0)
    assert status == RefundEligibilityStatus.ELIGIBLE
