from flask import request
from flask_login import current_user
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models.audit_log import AuditLog


def record_audit_event(action, description=None):
    try:
        authenticated = current_user.is_authenticated

        log = AuditLog(
            user_id=current_user.id if authenticated else None,
            username=current_user.username if authenticated else "System",
            role=current_user.role if authenticated else "system",
            action=action,
            description=description,
            ip_address=request.remote_addr
        )

        db.session.add(log)
        db.session.commit()

        return True

    except SQLAlchemyError:
        db.session.rollback()
        return False