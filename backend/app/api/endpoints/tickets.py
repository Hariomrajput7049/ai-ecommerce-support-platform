from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import or_

from backend.app.api.deps import get_db, get_current_user, require_staff_user
from backend.app.core.exceptions import AppException
from backend.app.models.models import Ticket, Order, User, Message
from backend.app.models.enums import UserRole, TicketStatus, TicketPriority, MessageSenderType
from backend.app.schemas.schemas import (
    TicketCreate, TicketStatusPriorityUpdate, TicketLinkOrder, TicketResponse, TicketDetailResponse
)
from backend.app.services.audit_service import AuditService
from backend.app.agent.agent import SupportAgent

router = APIRouter(prefix="/tickets", tags=["Tickets"])


@router.post("", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
def create_ticket(
    req: TicketCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if req.order_id:
        order = db.query(Order).filter(Order.id == req.order_id).first()
        if not order:
            raise AppException(status_code=404, code="NOT_FOUND", message=f"Order #{req.order_id} not found.")
        if current_user.role == UserRole.CUSTOMER and order.customer_id != current_user.id:
            # Customers get 404 (not 403) for other customers' resources
            raise AppException(status_code=404, code="NOT_FOUND", message=f"Order #{req.order_id} not found.")

    ticket = Ticket(
        customer_id=current_user.id,
        order_id=req.order_id,
        subject=req.subject,
        description=req.description,
        category=req.category,
        status=TicketStatus.OPEN,
        priority=TicketPriority.MEDIUM
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)

    # Save initial customer message and immediately trigger AI Support Agent
    SupportAgent.run_turn(
        db=db,
        ticket_id=ticket.id,
        customer_id=current_user.id,
        new_customer_message=req.description,
        save_customer_message=True
    )

    AuditService.log_event(
        db=db,
        actor_id=current_user.id,
        action="ticket_created",
        entity_type="ticket",
        entity_id=ticket.id,
        metadata={"subject": req.subject, "order_id": req.order_id}
    )

    return ticket


@router.get("", response_model=List[TicketResponse])
def list_tickets(
    q: Optional[str] = Query(None, description="Search term in subject or description"),
    status_filter: Optional[TicketStatus] = Query(None, alias="status"),
    priority_filter: Optional[TicketPriority] = Query(None, alias="priority"),
    category_filter: Optional[str] = Query(None, alias="category"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Ticket)

    if current_user.role == UserRole.CUSTOMER:
        query = query.filter(Ticket.customer_id == current_user.id)
    else:
        # Staff search & filtering
        if status_filter:
            query = query.filter(Ticket.status == status_filter)
        if priority_filter:
            query = query.filter(Ticket.priority == priority_filter)
        if category_filter:
            query = query.filter(Ticket.category.ilike(f"%{category_filter}%"))
        if q:
            search_pattern = f"%{q}%"
            query = query.filter(
                or_(
                    Ticket.subject.ilike(search_pattern),
                    Ticket.description.ilike(search_pattern)
                )
            )

    tickets = query.order_by(Ticket.created_at.desc()).all()
    return tickets


@router.get("/{ticket_id}", response_model=TicketDetailResponse)
def get_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise AppException(
            status_code=status.HTTP_404_NOT_FOUND,
            code="NOT_FOUND",
            message=f"Ticket #{ticket_id} not found."
        )

    # Customers get 404 (not 403) for other customers' resources
    if current_user.role == UserRole.CUSTOMER and ticket.customer_id != current_user.id:
        raise AppException(
            status_code=status.HTTP_404_NOT_FOUND,
            code="NOT_FOUND",
            message=f"Ticket #{ticket_id} not found."
        )

    return ticket


@router.patch("/{ticket_id}", response_model=TicketResponse)
def update_ticket_status_priority(
    ticket_id: int,
    req: TicketStatusPriorityUpdate,
    db: Session = Depends(get_db),
    staff_user: User = Depends(require_staff_user)
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise AppException(
            status_code=status.HTTP_404_NOT_FOUND,
            code="NOT_FOUND",
            message=f"Ticket #{ticket_id} not found."
        )

    updated_fields = {}
    if req.status is not None:
        ticket.status = req.status
        updated_fields["status"] = req.status.value
    if req.priority is not None:
        ticket.priority = req.priority
        updated_fields["priority"] = req.priority.value

    db.commit()
    db.refresh(ticket)

    AuditService.log_event(
        db=db,
        actor_id=staff_user.id,
        action="ticket_updated",
        entity_type="ticket",
        entity_id=ticket.id,
        metadata=updated_fields
    )

    return ticket


@router.patch("/{ticket_id}/link-order", response_model=TicketDetailResponse)
def link_order_to_ticket(
    ticket_id: int,
    req: TicketLinkOrder,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise AppException(
            status_code=status.HTTP_404_NOT_FOUND,
            code="NOT_FOUND",
            message=f"Ticket #{ticket_id} not found."
        )

    if current_user.role == UserRole.CUSTOMER and ticket.customer_id != current_user.id:
        raise AppException(
            status_code=status.HTTP_404_NOT_FOUND,
            code="NOT_FOUND",
            message=f"Ticket #{ticket_id} not found."
        )

    # Validate order
    order = db.query(Order).filter(Order.id == req.order_id).first()
    if not order:
        raise AppException(
            status_code=status.HTTP_404_NOT_FOUND,
            code="NOT_FOUND",
            message=f"Order #{req.order_id} not found."
        )

    if current_user.role == UserRole.CUSTOMER and order.customer_id != current_user.id:
        raise AppException(
            status_code=status.HTTP_404_NOT_FOUND,
            code="NOT_FOUND",
            message=f"Order #{req.order_id} not found."
        )

    # Update ticket's order_id
    ticket.order_id = req.order_id
    db.commit()
    db.refresh(ticket)

    # Trigger agent turn with linked order prompt
    item_names = ", ".join([item.name for item in order.items]) if order.items else "item"
    link_msg = f"I have linked Order #{order.id} ({item_names}) to this ticket. Please check the order details and return/refund policy."

    SupportAgent.run_turn(
        db=db,
        ticket_id=ticket.id,
        customer_id=ticket.customer_id,
        new_customer_message=link_msg,
        save_customer_message=True
    )

    AuditService.log_event(
        db=db,
        actor_id=current_user.id,
        action="ticket_order_linked",
        entity_type="ticket",
        entity_id=ticket.id,
        metadata={"order_id": req.order_id}
    )

    db.refresh(ticket)
    return ticket
