import hashlib
from datetime import datetime, timezone
from typing import Optional, Tuple, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from backend.app.models.models import Refund, Ticket, Order, Escalation, Message
from backend.app.models.enums import (
    RefundStatus, TicketStatus, TicketPriority,
    EscalationDecision, MessageSenderType, RefundEligibilityStatus
)
from backend.app.services.refund_policy_service import RefundPolicyService
from backend.app.services.audit_service import AuditService
from backend.app.core.exceptions import AppException
from backend.app.core.logging_config import logger


class SimulatedPaymentService:
    """Simulated payment gateway for refund payout rails."""
    @staticmethod
    def process_payout(order_id: int, amount: float) -> Dict[str, Any]:
        # Simulated success payout
        return {
            "success": True,
            "gateway_txn_id": f"txn_sim_{order_id}_{int(amount*100)}_{int(datetime.now(timezone.utc).timestamp())}",
            "amount": amount,
            "status": "settled"
        }


class RefundService:
    @staticmethod
    def generate_idempotency_key(order_id: int, ticket_id: int, amount: float) -> str:
        raw_string = f"{order_id}_{ticket_id}_{amount:.2f}"
        return hashlib.sha256(raw_string.encode("utf-8")).hexdigest()

    @classmethod
    def create_refund(
        cls,
        db: Session,
        customer_id: int,
        order_id: int,
        ticket_id: int,
        amount: float,
        reason: str,
        reviewed_by: Optional[int] = None,
        force_process: bool = False
    ) -> Tuple[bool, str, Optional[Refund], Optional[Escalation]]:
        """
        Creates a refund following policy rules and idempotency.
        If force_process is True (e.g. from human escalation approval), skips amount escalation threshold.
        """
        # Verify ticket existence and ownership
        ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
        if not ticket or ticket.customer_id != customer_id:
            raise AppException(status_code=404, code="NOT_FOUND", message="Ticket not found or unauthorized.")

        # Check idempotency key first
        idempotency_key = cls.generate_idempotency_key(order_id, ticket_id, amount)
        existing_refund = db.query(Refund).filter(Refund.idempotency_key == idempotency_key).first()
        if existing_refund:
            logger.info(f"Idempotent retry detected for key: {idempotency_key}, returning existing refund #{existing_refund.id}")
            if existing_refund.status in [RefundStatus.PROCESSED, RefundStatus.APPROVED]:
                ticket.status = TicketStatus.RESOLVED
                db.commit()
            return (
                True,
                f"Refund already recorded with status '{existing_refund.status.value}'. Existing reference #{existing_refund.id}.",
                existing_refund,
                None
            )

        # Policy evaluation
        status_eval, eval_msg = RefundPolicyService.evaluate(db, customer_id, order_id, amount)

        if status_eval == RefundEligibilityStatus.NOT_FOUND_OR_FORBIDDEN:
            raise AppException(status_code=404, code="NOT_FOUND", message=eval_msg)

        if status_eval == RefundEligibilityStatus.INVALID_AMOUNT:
            return False, eval_msg, None, None

        if status_eval == RefundEligibilityStatus.ALREADY_REFUNDED:
            return False, eval_msg, None, None

        if status_eval == RefundEligibilityStatus.WINDOW_EXPIRED:
            # Record audit event and return rejection
            AuditService.log_event(
                db=db,
                actor_id=customer_id,
                action="refund_rejected",
                entity_type="order",
                entity_id=order_id,
                metadata={"reason": "WINDOW_EXPIRED", "message": eval_msg}
            )
            return False, eval_msg, None, None

        if status_eval == RefundEligibilityStatus.NEEDS_ESCALATION and not force_process:
            # High-value refund (> ₹5,000): Create escalation record, do not auto-process
            escalation = Escalation(
                ticket_id=ticket.id,
                summary=f"High-value refund request of ₹{amount:.2f} for Order #{order_id}. Reason: {reason}",
                priority=TicketPriority.HIGH,
                decision=EscalationDecision.PENDING,
                internal_note="Automated check: requested amount exceeds ₹5,000 threshold. Requires manager approval."
            )
            ticket.status = TicketStatus.ESCALATED
            db.add(escalation)
            db.commit()
            db.refresh(escalation)

            # Audit event
            AuditService.log_event(
                db=db,
                actor_id=customer_id,
                action="escalation_created",
                entity_type="escalation",
                entity_id=escalation.id,
                metadata={"order_id": order_id, "amount": amount, "priority": "high"}
            )
            AuditService.log_event(
                db=db,
                actor_id=customer_id,
                action="refund_requested",
                entity_type="ticket",
                entity_id=ticket.id,
                metadata={"amount": amount, "escalated": True}
            )

            msg = f"Your refund request for ₹{amount:.2f} exceeds our automated processing limit (₹5,000) and has been escalated to senior support staff for review (Escalation ID #{escalation.id})."
            return True, msg, None, escalation

        # ELIGIBLE or force_process (approved escalation)
        # 1. Audit refund requested
        AuditService.log_event(
            db=db,
            actor_id=customer_id,
            action="refund_requested",
            entity_type="order",
            entity_id=order_id,
            metadata={"amount": amount, "reason": reason}
        )

        # 2. Simulated payment gateway call
        payment_result = SimulatedPaymentService.process_payout(order_id, amount)

        # 3. Create Refund record with idempotency key
        refund = Refund(
            order_id=order_id,
            ticket_id=ticket_id,
            amount=amount,
            reason=reason,
            status=RefundStatus.PROCESSED,
            requested_by=customer_id,
            reviewed_by=reviewed_by,
            idempotency_key=idempotency_key
        )
        db.add(refund)

        # Update ticket status
        ticket.status = TicketStatus.RESOLVED

        try:
            db.commit()
            db.refresh(refund)
        except IntegrityError:
            db.rollback()
            # In case of concurrent race condition on idempotency key
            existing = db.query(Refund).filter(Refund.idempotency_key == idempotency_key).first()
            if existing:
                return True, f"Refund already recorded. Reference #{existing.id}.", existing, None
            raise

        # 4. Audit events
        if reviewed_by:
            AuditService.log_event(
                db=db,
                actor_id=reviewed_by,
                action="refund_approved",
                entity_type="refund",
                entity_id=refund.id,
                metadata={"amount": amount}
            )

        AuditService.log_event(
            db=db,
            actor_id=reviewed_by or customer_id,
            action="refund_processed",
            entity_type="refund",
            entity_id=refund.id,
            metadata={"amount": amount, "gateway_txn_id": payment_result.get("gateway_txn_id")}
        )

        return True, f"Refund of ₹{amount:.2f} successfully processed for Order #{order_id}.", refund, None
