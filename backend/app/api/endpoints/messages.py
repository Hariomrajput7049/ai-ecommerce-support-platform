from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.app.api.deps import get_db, get_current_user
from backend.app.core.exceptions import AppException
from backend.app.models.models import Ticket, Message, User
from backend.app.models.enums import UserRole, MessageSenderType, TicketStatus
from backend.app.schemas.schemas import MessageCreate, MessageResponse
from backend.app.agent.agent import SupportAgent

router = APIRouter(prefix="/tickets/{ticket_id}/messages", tags=["Messages"])


@router.get("", response_model=List[MessageResponse])
def list_messages(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise AppException(status_code=404, code="NOT_FOUND", message=f"Ticket #{ticket_id} not found.")

    if current_user.role == UserRole.CUSTOMER and ticket.customer_id != current_user.id:
        # Customers get 404 (not 403) for other customers' resources
        raise AppException(status_code=404, code="NOT_FOUND", message=f"Ticket #{ticket_id} not found.")

    messages = db.query(Message).filter(Message.ticket_id == ticket_id).order_by(Message.created_at.asc()).all()

    # If ticket has customer messages but no AI agent or staff reply yet, auto-trigger AI reply
    has_agent_reply = any(m.sender_type in [MessageSenderType.AGENT, MessageSenderType.STAFF] for m in messages)
    if not has_agent_reply and len(messages) > 0 and current_user.role == UserRole.CUSTOMER:
        SupportAgent.run_turn(
            db=db,
            ticket_id=ticket.id,
            customer_id=ticket.customer_id,
            save_customer_message=False
        )
        messages = db.query(Message).filter(Message.ticket_id == ticket_id).order_by(Message.created_at.asc()).all()

    return messages


@router.post("", response_model=List[MessageResponse], status_code=status.HTTP_201_CREATED)
def post_message(
    ticket_id: int,
    req: MessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise AppException(status_code=404, code="NOT_FOUND", message=f"Ticket #{ticket_id} not found.")

    if current_user.role == UserRole.CUSTOMER:
        if ticket.customer_id != current_user.id:
            raise AppException(status_code=404, code="NOT_FOUND", message=f"Ticket #{ticket_id} not found.")

        # Post customer message and trigger AI Support Agent
        agent_reply = SupportAgent.run_turn(
            db=db,
            ticket_id=ticket.id,
            customer_id=current_user.id,
            new_customer_message=req.content
        )

        # Return full updated list of messages for the ticket
        updated_messages = db.query(Message).filter(Message.ticket_id == ticket_id).order_by(Message.created_at.asc()).all()
        return updated_messages

    else:
        # Staff message
        staff_msg = Message(
            ticket_id=ticket.id,
            sender_type=MessageSenderType.STAFF,
            content=req.content
        )
        db.add(staff_msg)
        if ticket.status == TicketStatus.AWAITING_CUSTOMER:
            pass  # keep awaiting customer
        else:
            ticket.status = TicketStatus.IN_PROGRESS

        db.commit()
        db.refresh(staff_msg)

        updated_messages = db.query(Message).filter(Message.ticket_id == ticket_id).order_by(Message.created_at.asc()).all()
        return updated_messages
