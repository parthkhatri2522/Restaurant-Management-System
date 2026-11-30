from flask import Blueprint, jsonify, request

from app.extensions import db
from app.models.audit_log import AuditLog
from app.permissions import permission_required


audit_bp = Blueprint("audit", __name__)


@audit_bp.route("/api/audit-logs", methods=["GET"])
@permission_required("audits.view")
def get_audit_logs():
    try:
        page = request.args.get("page", 1, type=int)
        per_page = request.args.get("per_page", 20, type=int)

        if page < 1 or per_page < 1 or per_page > 100:
            return jsonify({
                "status": "error",
                "message": "Invalid pagination parameters"
            }), 400

        query = AuditLog.query

        action = request.args.get("action", "").strip()
        username = request.args.get("username", "").strip()

        if action:
            query = query.filter(AuditLog.action == action)

        if username:
            query = query.filter(
                AuditLog.username.ilike(f"%{username}%")
            )

        pagination = query.order_by(
            AuditLog.created_at.desc()
        ).paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )

        return jsonify({
            "status": "success",
            "logs": [log.to_dict() for log in pagination.items],
            "pagination": {
                "page": pagination.page,
                "per_page": pagination.per_page,
                "total": pagination.total,
                "pages": pagination.pages
            }
        }), 200

    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({
            "status": "error",
            "message": "Unable to retrieve audit logs"
        }), 500