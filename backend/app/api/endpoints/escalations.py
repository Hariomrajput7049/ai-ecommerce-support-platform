from typing import List, Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.api.deps import get_db, require_staff_user
from backend.app.core.exceptions import AppException
from backend.app.models.models import Escalation, User
from backend.app.models.enums import EscalationDecision
from backend.app.schemas.schemas import (
    EscalationResponse, EscalationDecisionRequest, EscalationAssignRequest, EscalationNoteRequest
)
from backend.app.services.escalation_service import EscalationService

router = APIRouter(prefix="/escalations", tags=["Escalations"])


@router.get("", response_model=List[EscalationResponse])
def list_escalations(
    decision: Optional[EscalationDecision] = None,
    db: Session = Depends(get_db),
    _staff: User = Depends(require_staff_user)
):
    query = db.query(Escalation)
    if decision:
        query = query.filter(Escalation.decision == decision)
    escalations = query.order_by(Escalation.created_at.desc()).all()
    return escalations


@router.get("/{escalation_id}", response_model=EscalationResponse)
def get_escalation(
    escalation_id: int,
    db: Session = Depends(get_db),
    _staff: User = Depends(require_staff_user)
):
    escalation = db.query(Escalation).filter(Escalation.id == escalation_id).first()
    if not escalation:
        raise AppException(status_code=404, code="NOT_FOUND", message="Escalation not found")
    return escalation


@router.post("/{escalation_id}/assign", response_model=EscalationResponse)
def assign_escalation(
    escalation_id: int,
    req: EscalationAssignRequest,
    db: Session = Depends(get_db),
    staff_user: User = Depends(require_staff_user)
):
    return EscalationService.assign_escalation(
        db=db,
        escalation_id=escalation_id,
        assigned_to_id=req.assigned_to,
        staff_actor_id=staff_user.id
    )


@router.post("/{escalation_id}/decide", response_model=EscalationResponse)
def decide_escalation(
    escalation_id: int,
    req: EscalationDecisionRequest,
    db: Session = Depends(get_db),
    staff_user: User = Depends(require_staff_user)
):
    escalation, _ = EscalationService.decide(
        db=db,
        escalation_id=escalation_id,
        decision=req.decision,
        staff_actor_id=staff_user.id,
        note=req.note
    )
    return escalation


@router.post("/{escalation_id}/notes", response_model=EscalationResponse)
def add_escalation_note(
    escalation_id: int,
    req: EscalationNoteRequest,
    db: Session = Depends(get_db),
    staff_user: User = Depends(require_staff_user)
):
    return EscalationService.add_note(
        db=db,
        escalation_id=escalation_id,
        internal_note=req.internal_note,
        staff_actor_id=staff_user.id
    )
