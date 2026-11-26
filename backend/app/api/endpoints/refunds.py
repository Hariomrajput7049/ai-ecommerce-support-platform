from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.app.api.deps import get_db, get_current_user, require_staff_user
from backend.app.core.exceptions import AppException
from backend.app.models.models import Refund, Ticket, Order, User
from backend.app.models.enums import UserRole, RefundStatus, TicketStatus
from backend.app.schemas.schemas import RefundCreate, RefundResponse, RefundAction
from backend.app.services.refund_service import RefundService, SimulatedPaymentService
from backend.app.services.audit_service import AuditService

router = APIRouter(prefix="/refunds", tags=["Refunds"])


@router.post("", response_model=RefundResponse, status_code=status.HTTP_201_CREATED)
def request_refund(
    req: RefundCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Customer requests a refund for their own order linked to a ticket.
    """
    success, message, refund_record, escalation = RefundService.create_refund(
        db=db,
        customer_id=current_user.id,
        order_id=req.order_id,
        ticket_id=req.ticket_id,
        amount=req.amount,
        reason=req.reason
    )

    if not success:
        raise AppException(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="REFUND_INELIGIBLE",
            message=message
        )

    if refund_record:
        return refund_record
    elif escalation:
        # Escalation was created instead of instant refund
        raise AppException(
            status_code=status.HTTP_202_ACCEPTED,
            code="ESCALATION_REQUIRED",
            message=message
        )

    raise AppException(status_code=400, code="UNKNOWN_STATE", message=message)


@router.get("", response_model=List[RefundResponse])
def list_refunds(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Refund)
    if current_user.role == UserRole.CUSTOMER:
        query = query.filter(Refund.requested_by == current_user.id)
    refunds = query.order_by(Refund.created_at.desc()).all()
    return refunds


@router.get("/{refund_id}", response_model=RefundResponse)
def get_refund(
    refund_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    refund = db.query(Refund).filter(Refund.id == refund_id).first()
    if not refund:
        raise AppException(status_code=404, code="NOT_FOUND", message=f"Refund #{refund_id} not found.")

    if current_user.role == UserRole.CUSTOMER and refund.requested_by != current_user.id:
        raise AppException(status_code=404, code="NOT_FOUND", message=f"Refund #{refund_id} not found.")

    return refund


@router.post("/{refund_id}/approve", response_model=RefundResponse)
def approve_refund(
    refund_id: int,
    db: Session = Depends(get_db),
    staff_user: User = Depends(require_staff_user)
):
    refund = db.query(Refund).filter(Refund.id == refund_id).first()
    if not refund:
        raise AppException(status_code=404, code="NOT_FOUND", message="Refund not found")

    if refund.status in [RefundStatus.APPROVED, RefundStatus.PROCESSED]:
        return refund

    payment = SimulatedPaymentService.process_payout(refund.order_id, refund.amount)
    refund.status = RefundStatus.PROCESSED
    refund.reviewed_by = staff_user.id

    ticket = db.query(Ticket).filter(Ticket.id == refund.ticket_id).first()
    if ticket:
        ticket.status = TicketStatus.RESOLVED

    db.commit()
    db.refresh(refund)

    AuditService.log_event(
        db=db,
        actor_id=staff_user.id,
        action="refund_approved",
        entity_type="refund",
        entity_id=refund.id,
        metadata={"amount": refund.amount, "gateway_txn_id": payment.get("gateway_txn_id")}
    )

    return refund


@router.post("/{refund_id}/reject", response_model=RefundResponse)
def reject_refund(
    refund_id: int,
    req: RefundAction,
    db: Session = Depends(get_db),
    staff_user: User = Depends(require_staff_user)
):
    refund = db.query(Refund).filter(Refund.id == refund_id).first()
    if not refund:
        raise AppException(status_code=404, code="NOT_FOUND", message="Refund not found")

    refund.status = RefundStatus.REJECTED
    refund.reviewed_by = staff_user.id

    ticket = db.query(Ticket).filter(Ticket.id == refund.ticket_id).first()
    if ticket:
        ticket.status = TicketStatus.CLOSED

    db.commit()
    db.refresh(refund)

    AuditService.log_event(
        db=db,
        actor_id=staff_user.id,
        action="refund_rejected",
        entity_type="refund",
        entity_id=refund.id,
        metadata={"reason": req.reason or "Staff rejected"}
    )

    return refund
