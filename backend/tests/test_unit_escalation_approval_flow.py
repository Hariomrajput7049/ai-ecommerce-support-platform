import pytest
from backend.app.models.models import Ticket, Escalation, Refund, Message, AuditEvent
from backend.app.models.enums import TicketStatus, TicketPriority, EscalationDecision, RefundStatus
from backend.app.services.escalation_service import EscalationService
from backend.app.services.refund_service import RefundService


def test_unit_escalation_approval_executes_refund_and_audits(db_session):
    """
    Unit test: Staff approves escalation -> executes refund through RefundService,
    updates ticket to resolved, posts notification message, and creates audit events.
    """
    # 1. Create a ticket and escalation for Order 3 (₹24,999)
    ticket = Ticket(
        customer_id=1,
        order_id=3,
        subject="High value TV return",
        description="Flickering panel",
        category="Electronics",
        status=TicketStatus.ESCALATED,
        priority=TicketPriority.HIGH
    )
    db_session.add(ticket)
    db_session.commit()
    db_session.refresh(ticket)

    escalation = Escalation(
        ticket_id=ticket.id,
        summary="High-value refund request of ₹24999.00 for Order #3. Reason: Defective panel",
        priority=TicketPriority.HIGH,
        decision=EscalationDecision.PENDING
    )
    db_session.add(escalation)
    db_session.commit()
    db_session.refresh(escalation)

    # 2. Staff approves escalation (staff ID 3: agent)
    esc, msg = EscalationService.decide(
        db=db_session,
        escalation_id=escalation.id,
        decision=EscalationDecision.APPROVED,
        staff_actor_id=3,
        note="Approved after reviewing technician verification photos."
    )

    assert esc.decision == EscalationDecision.APPROVED

    # Check refund record was created and processed
    refund = db_session.query(Refund).filter(Refund.order_id == 3).first()
    assert refund is not None
    assert refund.amount == 24999.0
    assert refund.status == RefundStatus.PROCESSED
    assert refund.reviewed_by == 3

    # Check ticket status is RESOLVED
    db_session.refresh(ticket)
    assert ticket.status == TicketStatus.RESOLVED

    # Check message sent to customer
    staff_msg = db_session.query(Message).filter(Message.ticket_id == ticket.id).first()
    assert staff_msg is not None
    assert "approved" in staff_msg.content.lower()

    # Check audit events recorded
    audit_decided = db_session.query(AuditEvent).filter(
        AuditEvent.action == "escalation_decided",
        AuditEvent.entity_id == escalation.id
    ).first()
    assert audit_decided is not None

    audit_processed = db_session.query(AuditEvent).filter(
        AuditEvent.action == "refund_processed",
        AuditEvent.entity_id == refund.id
    ).first()
    assert audit_processed is not None


def test_unit_escalation_rejection_flow(db_session):
    """
    Unit test: Staff rejects escalation -> ticket closed, customer notified, audit recorded.
    """
    ticket = Ticket(
        customer_id=1,
        order_id=1,
        subject="Damage claim",
        description="Scratched box",
        category="Electronics",
        status=TicketStatus.ESCALATED,
        priority=TicketPriority.MEDIUM
    )
    db_session.add(ticket)
    db_session.commit()
    db_session.refresh(ticket)

    escalation = Escalation(
        ticket_id=ticket.id,
        summary="Refund request of ₹2499.00 for Order #1.",
        priority=TicketPriority.MEDIUM,
        decision=EscalationDecision.PENDING
    )
    db_session.add(escalation)
    db_session.commit()
    db_session.refresh(escalation)

    esc, _ = EscalationService.decide(
        db=db_session,
        escalation_id=escalation.id,
        decision=EscalationDecision.REJECTED,
        staff_actor_id=3,
        note="Cosmetic damage to external shipping box only, product intact."
    )
    assert esc.decision == EscalationDecision.REJECTED
    db_session.refresh(ticket)
    assert ticket.status == TicketStatus.CLOSED

    # Customer message
    last_msg = db_session.query(Message).filter(Message.ticket_id == ticket.id).order_by(Message.id.desc()).first()
    assert "declined" in last_msg.content.lower() or "rejected" in last_msg.content.lower()


def test_unit_escalation_request_more_info_flow(db_session):
    """
    Unit test: Staff requests more info -> ticket status set to awaiting_customer, message posted.
    """
    ticket = Ticket(
        customer_id=1,
        order_id=1,
        subject="Sound issue",
        description="Not working",
        category="Electronics",
        status=TicketStatus.ESCALATED,
        priority=TicketPriority.MEDIUM
    )
    db_session.add(ticket)
    db_session.commit()
    db_session.refresh(ticket)

    escalation = Escalation(
        ticket_id=ticket.id,
        summary="Refund request for Order #1.",
        priority=TicketPriority.MEDIUM,
        decision=EscalationDecision.PENDING
    )
    db_session.add(escalation)
    db_session.commit()
    db_session.refresh(escalation)

    esc, _ = EscalationService.decide(
        db=db_session,
        escalation_id=escalation.id,
        decision=EscalationDecision.MORE_INFO_REQUESTED,
        staff_actor_id=3,
        note="Please upload a photo of the serial number on the charging case."
    )
    assert esc.decision == EscalationDecision.MORE_INFO_REQUESTED
    db_session.refresh(ticket)
    assert ticket.status == TicketStatus.AWAITING_CUSTOMER

    last_msg = db_session.query(Message).filter(Message.ticket_id == ticket.id).order_by(Message.id.desc()).first()
    assert "serial number" in last_msg.content.lower()
