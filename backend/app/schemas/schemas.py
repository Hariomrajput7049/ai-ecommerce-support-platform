from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from backend.app.models.enums import (
    UserRole, TicketStatus, TicketPriority, RefundStatus,
    EscalationDecision, MessageSenderType
)


# Auth & Users
class UserRegister(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6)
    role: Optional[UserRole] = UserRole.CUSTOMER


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    role: UserRole
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Orders
class OrderItemCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    category: str = Field(default="General", min_length=1, max_length=100)
    price: float = Field(..., gt=0)
    qty: int = Field(default=1, ge=1)


class OrderCreate(BaseModel):
    items: List[OrderItemCreate] = Field(..., min_length=1)
    days_ago_delivered: int = Field(default=2, ge=0, le=365)
    status: str = Field(default="delivered")


class OrderItemResponse(BaseModel):
    id: int
    order_id: int
    name: str
    category: str
    price: float
    qty: int

    model_config = ConfigDict(from_attributes=True)


class OrderResponse(BaseModel):
    id: int
    customer_id: int
    status: str
    delivery_date: Optional[datetime]
    total_amount: float
    created_at: datetime
    items: List[OrderItemResponse] = []

    model_config = ConfigDict(from_attributes=True)


# Tickets
class TicketCreate(BaseModel):
    category: str = Field(..., min_length=1)
    subject: str = Field(..., min_length=3, max_length=255)
    description: str = Field(..., min_length=5)
    order_id: Optional[int] = None


class TicketLinkOrder(BaseModel):
    order_id: int


class TicketStatusPriorityUpdate(BaseModel):
    status: Optional[TicketStatus] = None
    priority: Optional[TicketPriority] = None


class TicketResponse(BaseModel):
    id: int
    customer_id: int
    order_id: Optional[int]
    subject: str
    description: str
    category: str
    status: TicketStatus
    priority: TicketPriority
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Messages
class MessageCreate(BaseModel):
    content: str = Field(..., min_length=1)


class MessageResponse(BaseModel):
    id: int
    ticket_id: int
    sender_type: MessageSenderType
    content: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TicketDetailResponse(TicketResponse):
    customer: Optional[UserResponse] = None
    order: Optional[OrderResponse] = None
    messages: List[MessageResponse] = []


# Refunds
class RefundCreate(BaseModel):
    order_id: int
    ticket_id: int
    amount: float = Field(..., gt=0)
    reason: str = Field(..., min_length=3)


class RefundResponse(BaseModel):
    id: int
    order_id: int
    ticket_id: int
    amount: float
    reason: str
    status: RefundStatus
    requested_by: Optional[int]
    reviewed_by: Optional[int]
    idempotency_key: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RefundAction(BaseModel):
    reason: Optional[str] = None


# Escalations
class EscalationDecisionRequest(BaseModel):
    decision: EscalationDecision  # approved, rejected, more_info_requested
    note: Optional[str] = None


class EscalationAssignRequest(BaseModel):
    assigned_to: int


class EscalationNoteRequest(BaseModel):
    internal_note: str = Field(..., min_length=1)


class EscalationResponse(BaseModel):
    id: int
    ticket_id: int
    summary: str
    priority: TicketPriority
    assigned_to: Optional[int]
    decision: EscalationDecision
    internal_note: Optional[str]
    created_at: datetime
    updated_at: datetime
    ticket: Optional[TicketResponse] = None
    assignee: Optional[UserResponse] = None

    model_config = ConfigDict(from_attributes=True)
