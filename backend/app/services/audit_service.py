import json
from typing import Optional, Any
from sqlalchemy.orm import Session
from backend.app.models.models import AuditEvent
from backend.app.core.logging_config import logger


class AuditService:
    @staticmethod
    def log_event(
        db: Session,
        actor_id: Optional[int],
        action: str,
        entity_type: str,
        entity_id: int,
        metadata: Optional[Any] = None
    ) -> AuditEvent:
        metadata_str = None
        if metadata is not None:
            if isinstance(metadata, str):
                metadata_str = metadata
            else:
                try:
                    metadata_str = json.dumps(metadata)
                except Exception:
                    metadata_str = str(metadata)

        audit = AuditEvent(
            actor_id=actor_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            metadata_json=metadata_str
        )
        db.add(audit)
        db.commit()
        db.refresh(audit)

        logger.info(
            f"Audit event logged: action={action}, entity={entity_type}#{entity_id}, actor={actor_id}",
            extra={"props": {"action": action, "entity_type": entity_type, "entity_id": entity_id, "actor_id": actor_id}}
        )
        return audit
