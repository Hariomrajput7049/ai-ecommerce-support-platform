import re
from datetime import datetime, timezone
from typing import Optional, Tuple
from sqlalchemy.orm import Session

from backend.app.models.models import Escalation, Ticket, Message, User
from backend.app.models.enums import (
    EscalationDecision, TicketStatus, MessageSenderType, UserRole
)
from backend.app.services.refund_service import RefundService
from backend.app.services.audit_service import AuditService
from backend.app.core.exceptions import AppException
from backend.app.core.logging_config import logger


class EscalationService:
    @staticmethod
    def assign_escalation(
        db: Session,
        escalation_id: int,
        assigned_to_id: int,
        staff_actor_id: int
    ) -> Escalation:
        escalation = db.query(Escalation).filter(Escalation.id == escalation_id).first()
        if not escalation:
            raise AppException(status_code=404, code="NOT_FOUND", message="Escalation not found")

        assignee = db.query(User).filter(User.id == assigned_to_id).first()
        if not assignee or assignee.role not in [UserRole.AGENT, UserRole.ADMIN]:
            raise AppException(status_code=400, code="BAD_REQUEST", message="Assignee must be a staff user (agent or admin)")

        escalation.assigned_to = assigned_to_id
        db.commit()
        db.refresh(escalation)

        AuditService.log_event(
            db=db,
            actor_id=staff_actor_id,
            action="escalation_assigned",
            entity_type="escalation",
            entity_id=escalation.id,
            metadata={"assigned_to": assigned_to_id}
        )
        return escalation

    @staticmethod
    def add_note(
        db: Session,
        escalation_id: int,
        internal_note: str,
        staff_actor_id: int
    ) -> Escalation:
        escalation = db.query(Escalation).filter(Escalation.id == escalation_id).first()
        if not escalation:
            raise AppException(status_code=404, code="NOT_FOUND", message="Escalation not found")

        if escalation.internal_note:
            escalation.internal_note += f"\n[Staff #{staff_actor_id}]: {internal_note}"
        else:
            escalation.internal_note = f"[Staff #{staff_actor_id}]: {internal_note}"

        db.commit()
        db.refresh(escalation)
        return escalation

    @classmethod
    def decide(
        cls,
        db: Session,
        escalation_id: int,
        decision: EscalationDecision,
        staff_actor_id: int,
        note: Optional[str] = None
    ) -> Tuple[Escalation, str]:
        escalation = db.query(Escalation).filter(Escalation.id == escalation_id).first()
        if not escalation:
            raise AppException(status_code=404, code="NOT_FOUND", message="Escalation not found")

        ticket = db.query(Ticket).filter(Ticket.id == escalation.ticket_id).first()
        if not ticket:
            raise AppException(status_code=404, code="NOT_FOUND", message="Associated ticket not found")

        escalation.decision = decision
        if note:
            cls.add_note(db, escalation_id, f"Decision ({decision.value}): {note}", staff_actor_id)

        AuditService.log_event(
            db=db,
            actor_id=staff_actor_id,
            action="escalation_decided",
            entity_type="escalation",
            entity_id=escalation.id,
            metadata={"decision": decision.value, "note": note}
        )

        message_content = ""

        if decision == EscalationDecision.APPROVED:
            # Parse amount and order_id from summary if possible, or fallback to ticket.order_id
            amount = 0.0
            order_id = ticket.order_id

            # e.g. "High-value refund request of ₹24999.00 for Order #3. Reason: ..."
            amt_match = re.search(r"₹\s*([0-9]+(?:\.[0-9]+)?)", escalation.summary)
            if amt_match:
                amount = float(amt_match.group(1))
            elif ticket.order:
                amount = ticket.order.total_amount

            if not order_id and ticket.order_id:
                order_id = ticket.order_id

            if not order_id:
                raise AppException(status_code=400, code="BAD_REQUEST", message="Cannot approve refund without linked order")

            # Execute refund through RefundService (idempotent, audited)
            success, msg, refund_record, _ = RefundService.create_refund(
                db=db,
                customer_id=ticket.customer_id,
                order_id=order_id,
                ticket_id=ticket.id,
                amount=amount,
                reason=f"Approved by staff: {escalation.summary}",
                reviewed_by=staff_actor_id,
                force_process=True
            )

            ticket.status = TicketStatus.RESOLVED

            # Post message to customer
            staff_msg = Message(
                ticket_id=ticket.id,
                sender_type=MessageSenderType.STAFF,
                content=f"Your escalated refund request has been approved by our support team! A refund of ₹{amount:.2f} has been processed back to your original payment method. {note or ''}".strip()
            )
            db.add(staff_msg)
            db.commit()
            message_content = f"Escalation approved. {msg}"

        elif decision == EscalationDecision.REJECTED:
            ticket.status = TicketStatus.CLOSED

            AuditService.log_event(
                db=db,
                actor_id=staff_actor_id,
                action="refund_rejected",
                entity_type="escalation",
                entity_id=escalation.id,
                metadata={"reason": note or "Staff rejection"}
            )

            # Post message to customer
            staff_msg = Message(
                ticket_id=ticket.id,
                sender_type=MessageSenderType.STAFF,
                content=f"Your escalated refund request was reviewed and declined by support staff. Reason: {note or 'Does not meet eligibility guidelines.'}"
            )
            db.add(staff_msg)
            db.commit()
            message_content = "Escalation rejected and customer notified."

        elif decision == EscalationDecision.MORE_INFO_REQUESTED:
            ticket.status = TicketStatus.AWAITING_CUSTOMER

            # Post message to customer requesting info
            info_text = note or "Please provide more details or photos regarding your issue."
            staff_msg = Message(
                ticket_id=ticket.id,
                sender_type=MessageSenderType.STAFF,
                content=f"Support staff has reviewed your ticket and requested additional information: {info_text}"
            )
            db.add(staff_msg)
            db.commit()
            message_content = "Customer requested for additional information."

        db.refresh(escalation)
        return escalation, message_content
