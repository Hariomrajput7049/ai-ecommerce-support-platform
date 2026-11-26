from typing import Dict, Any, Optional
from sqlalchemy.orm import Session

from backend.app.models.models import Order, Ticket, Escalation
from backend.app.models.enums import TicketStatus, TicketPriority, EscalationDecision
from backend.app.services.refund_service import RefundService
from backend.app.services.audit_service import AuditService
from backend.app.rag.retriever import retriever
from backend.app.core.logging_config import logger


class AgentTools:
    """
    Tools exposed to the AI agent.
    CRITICAL SECURITY INVARIANT:
    All tools take customer_id from the authenticated context (JWT session),
    NEVER trusting identity passed by the LLM or user text.
    """

    @staticmethod
    def get_order_details(db: Session, customer_id: int, order_id: int) -> Dict[str, Any]:
        """
        Retrieves order details only if the order belongs to the authenticated customer.
        Returns safe generic error if order is not found or belongs to another customer.
        """
        order = db.query(Order).filter(Order.id == order_id).first()
        if not order or order.customer_id != customer_id:
            # Safe generic error, never leak another customer's data
            return {
                "success": False,
                "error": f"Order #{order_id} not found or inaccessible."
            }

        items = [
            {
                "id": it.id,
                "name": it.name,
                "category": it.category,
                "price": it.price,
                "qty": it.qty
            }
            for it in order.items
        ]

        delivery_str = order.delivery_date.isoformat() if order.delivery_date else None
        return {
            "success": True,
            "order_id": order.id,
            "status": order.status,
            "delivery_date": delivery_str,
            "total_amount": order.total_amount,
            "items": items
        }

    @staticmethod
    def search_return_policy(category: str) -> Dict[str, Any]:
        """
        Keyword & BM25 retrieval over docs/return_policy.md.
        """
        results = retriever.retrieve(category, top_k=2)
        if not results:
            return {
                "success": True,
                "category": category,
                "policy_summary": "Standard return window is 7 days from delivery date in original condition."
            }

        return {
            "success": True,
            "category": category,
            "matches": results
        }

    @staticmethod
    def process_refund(
        db: Session,
        customer_id: int,
        ticket_id: int,
        order_id: int,
        amount: float,
        reason: str
    ) -> Dict[str, Any]:
        """
        Executes refund policy validation and creates a refund or escalation.
        Re-validates ownership, category window, remaining balance, and high-value threshold.
        """
        try:
            success, message, refund, escalation = RefundService.create_refund(
                db=db,
                customer_id=customer_id,
                order_id=order_id,
                ticket_id=ticket_id,
                amount=amount,
                reason=reason
            )

            if escalation:
                return {
                    "success": True,
                    "action": "escalated",
                    "escalation_id": escalation.id,
                    "message": message
                }

            if refund:
                return {
                    "success": True,
                    "action": "refund_processed",
                    "refund_id": refund.id,
                    "amount": refund.amount,
                    "idempotency_key": refund.idempotency_key,
                    "message": message
                }

            return {
                "success": False,
                "action": "rejected",
                "message": message
            }
        except Exception as e:
            logger.error(f"Error in process_refund tool: {e}")
            return {
                "success": False,
                "error": "Failed to process refund request due to internal error."
            }

    @staticmethod
    def escalate_to_human(
        db: Session,
        customer_id: int,
        ticket_id: int,
        summary: str,
        priority: str = "medium"
    ) -> Dict[str, Any]:
        """
        Escalates a ticket for manual review by human support staff.
        """
        ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
        if not ticket or ticket.customer_id != customer_id:
            return {"success": False, "error": "Ticket not found or inaccessible."}

        p_enum = TicketPriority.MEDIUM
        try:
            p_enum = TicketPriority(priority.lower())
        except Exception:
            pass

        escalation = Escalation(
            ticket_id=ticket.id,
            summary=summary,
            priority=p_enum,
            decision=EscalationDecision.PENDING,
            internal_note="Escalated to human staff by AI agent."
        )
        ticket.status = TicketStatus.ESCALATED
        db.add(escalation)
        db.commit()
        db.refresh(escalation)

        AuditService.log_event(
            db=db,
            actor_id=customer_id,
            action="escalation_created",
            entity_type="escalation",
            entity_id=escalation.id,
            metadata={"summary": summary, "priority": p_enum.value}
        )

        return {
            "success": True,
            "escalation_id": escalation.id,
            "message": f"Ticket #{ticket_id} has been escalated to human support staff."
        }
