from datetime import datetime, timedelta, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from backend.app.api.deps import get_db, get_current_user
from backend.app.core.exceptions import AppException
from backend.app.models.models import Order, OrderItem, User
from backend.app.models.enums import UserRole
from backend.app.schemas.schemas import OrderCreate, OrderResponse

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(
    req: OrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Allows an authenticated user to add an order to their own account history.
    """
    now = datetime.now(timezone.utc)
    delivery_date = now - timedelta(days=req.days_ago_delivered) if req.status == "delivered" else None
    total_amount = sum(item.price * item.qty for item in req.items)

    order = Order(
        customer_id=current_user.id,
        status=req.status,
        delivery_date=delivery_date,
        total_amount=total_amount,
        created_at=now - timedelta(days=req.days_ago_delivered + 2)
    )
    db.add(order)
    db.flush()

    for item in req.items:
        db.add(OrderItem(
            order_id=order.id,
            name=item.name,
            category=item.category,
            price=item.price,
            qty=item.qty
        ))

    db.commit()
    db.refresh(order)
    return order


@router.get("", response_model=List[OrderResponse])
def list_orders(
    customer_id: Optional[int] = Query(None, description="Filter by customer ID (staff only)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Order)
    if current_user.role == UserRole.CUSTOMER:
        query = query.filter(Order.customer_id == current_user.id)
    elif customer_id:
        query = query.filter(Order.customer_id == customer_id)

    orders = query.order_by(Order.created_at.desc()).all()
    return orders


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise AppException(
            status_code=status.HTTP_404_NOT_FOUND,
            code="NOT_FOUND",
            message=f"Order #{order_id} not found."
        )

    # Customers get 404 (not 403) for other customers' resources
    if current_user.role == UserRole.CUSTOMER and order.customer_id != current_user.id:
        raise AppException(
            status_code=status.HTTP_404_NOT_FOUND,
            code="NOT_FOUND",
            message=f"Order #{order_id} not found."
        )

    return order
