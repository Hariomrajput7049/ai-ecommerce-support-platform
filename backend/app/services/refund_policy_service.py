import os
import re
from datetime import datetime, timezone
from typing import Dict, Optional, Tuple
from sqlalchemy.orm import Session
from backend.app.models.models import Order, Refund
from backend.app.models.enums import RefundEligibilityStatus, RefundStatus
from backend.app.core.config import settings
from backend.app.core.logging_config import logger


class RefundPolicyService:
    DEFAULT_WINDOWS: Dict[str, int] = {
        "electronics": 7,
        "clothing": 14,
        "books": 15,
        "home & kitchen": 10,
        "perishables": 0,
    }

    @classmethod
    def get_category_windows_from_policy(cls) -> Dict[str, int]:
        """
        Parses docs/return_policy.md to extract category return windows dynamically.
        Falls back to DEFAULT_WINDOWS if file is missing.
        """
        policy_path = settings.POLICY_FILE_PATH
        if not os.path.exists(policy_path):
            alt_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "docs", "return_policy.md")
            if os.path.exists(alt_path):
                policy_path = alt_path

        windows = dict(cls.DEFAULT_WINDOWS)
        if os.path.exists(policy_path):
            try:
                with open(policy_path, "r", encoding="utf-8") as f:
                    content = f.read()

                # Match patterns like:
                # ### Electronics
                # - **Return Window**: 7 days
                sections = re.findall(r"###\s+([^\n]+)\s*\n\s*-\s*\*\*Return Window\*\*:\s*(\d+)\s*days?", content, re.IGNORECASE)
                for cat, days in sections:
                    windows[cat.strip().lower()] = int(days)
            except Exception as e:
                logger.warning(f"Error parsing return policy file: {e}")

        return windows

    @classmethod
    def get_category_window(cls, category: str) -> int:
        cat_lower = category.lower().strip()
        windows = cls.get_category_windows_from_policy()
        for k, v in windows.items():
            if k in cat_lower or cat_lower in k:
                return v
        return 7  # default window

    @classmethod
    def evaluate(
        cls,
        db: Session,
        customer_id: int,
        order_id: int,
        amount: float
    ) -> Tuple[RefundEligibilityStatus, str]:
        """
        Evaluate refund eligibility according to business rules:
        - Ownership check
        - Valid amount (> 0 and <= remaining balance)
        - Already refunded check
        - Return window check (from policy document)
        - High-value threshold (> ₹5,000 -> NEEDS_ESCALATION)
        """
        # 1. Order lookup and ownership check
        order = db.query(Order).filter(Order.id == order_id).first()
        if not order or order.customer_id != customer_id:
            logger.info(f"Refund evaluation failed: order {order_id} not found or forbidden for customer {customer_id}")
            return (
                RefundEligibilityStatus.NOT_FOUND_OR_FORBIDDEN,
                "Order not found or does not belong to the authenticated customer."
            )

        # Check delivery
        if order.status.lower() != "delivered" or not order.delivery_date:
            return (
                RefundEligibilityStatus.INVALID_AMOUNT,
                f"Order #{order_id} is currently '{order.status}'. Refunds are only available for delivered items."
            )

        # 2. Amount validity check
        if amount <= 0:
            return (
                RefundEligibilityStatus.INVALID_AMOUNT,
                "Refund amount must be greater than zero."
            )

        # 3. Calculate already refunded amounts
        existing_refunds = db.query(Refund).filter(
            Refund.order_id == order_id,
            Refund.status.in_([RefundStatus.APPROVED, RefundStatus.PROCESSED, RefundStatus.PENDING])
        ).all()

        total_already_refunded = sum(r.amount for r in existing_refunds)
        remaining_balance = order.total_amount - total_already_refunded

        if remaining_balance <= 0:
            return (
                RefundEligibilityStatus.ALREADY_REFUNDED,
                f"Order #{order_id} has already been fully refunded (Total: ₹{order.total_amount:.2f})."
            )

        if round(amount, 2) > round(remaining_balance, 2):
            return (
                RefundEligibilityStatus.INVALID_AMOUNT,
                f"Requested amount ₹{amount:.2f} exceeds remaining refundable balance of ₹{remaining_balance:.2f}."
            )

        # 4. Check return window
        # Find minimum category return window among items in order
        min_window = 30
        primary_category = "General"
        if order.items:
            windows = [cls.get_category_window(item.category) for item in order.items]
            min_window = min(windows)
            primary_category = order.items[0].category

        now = datetime.now(timezone.utc)
        delivery_dt = order.delivery_date
        if delivery_dt.tzinfo is None:
            delivery_dt = delivery_dt.replace(tzinfo=timezone.utc)

        days_since_delivery = (now - delivery_dt).total_seconds() / 86400.0

        if days_since_delivery > min_window:
            return (
                RefundEligibilityStatus.WINDOW_EXPIRED,
                f"Return window expired for {primary_category}. The allowed window is {min_window} days from delivery, but {int(days_since_delivery)} days have elapsed."
            )

        # 5. Check high-value escalation threshold (> ₹5,000)
        if amount > 5000.0:
            return (
                RefundEligibilityStatus.NEEDS_ESCALATION,
                f"Refund amount ₹{amount:.2f} exceeds the automated threshold of ₹5,000.00 and requires human staff escalation."
            )

        # 6. Eligible
        return (
            RefundEligibilityStatus.ELIGIBLE,
            f"Order #{order_id} is eligible for a refund of ₹{amount:.2f}."
        )
