from datetime import datetime

from flask import Blueprint, jsonify, request, render_template
from flask_login import current_user

from app.extensions import db
from app.models.feedback import Feedback
from app.permissions import permission_required


feedback_bp = Blueprint("feedback", __name__)

FEEDBACK_CATEGORIES = [
    "Food",
    "Service",
    "Cleanliness",
    "Ambience",
    "Other"
]

FEEDBACK_STATUSES = ["new", "reviewed", "resolved"]


def validate_feedback(data):
    if not isinstance(data, dict):
        return None, "Invalid request data"

    try:
        rating = int(data.get("rating"))
    except (TypeError, ValueError):
        return None, "Rating must be a number between 1 and 5"

    if rating < 1 or rating > 5:
        return None, "Rating must be between 1 and 5"

    category = str(data.get("category", "")).strip()
    if category not in FEEDBACK_CATEGORIES:
        return None, "Please select a valid feedback category"

    comments = str(data.get("comments", "")).strip()
    if not comments:
        return None, "Comments are required"

    if len(comments) > 2000:
        return None, "Comments cannot exceed 2000 characters"

    name = str(data.get("customer_name", "")).strip()
    email = str(data.get("customer_email", "")).strip()

    if len(name) > 120:
        return None, "Customer name is too long"

    if len(email) > 150:
        return None, "Customer email is too long"

    if email and ("@" not in email or "." not in email.rsplit("@", 1)[-1]):
        return None, "Please enter a valid email address"

    return {
        "customer_name": name or None,
        "customer_email": email or None,
        "rating": rating,
        "category": category,
        "comments": comments
    }, None


@feedback_bp.route("/feedback/submit", methods=["GET"])
def submit_feedback_page():
    return render_template(
        "feedback_submit.html",
        categories=FEEDBACK_CATEGORIES
    )


@feedback_bp.route("/api/feedback", methods=["POST"])
def create_feedback():
    data, error = validate_feedback(request.get_json(silent=True))

    if error:
        return jsonify({
            "status": "error",
            "message": error
        }), 400

    feedback = Feedback(**data)

    try:
        db.session.add(feedback)
        db.session.commit()
    except Exception:
        db.session.rollback()
        return jsonify({
            "status": "error",
            "message": "Unable to submit feedback right now"
        }), 500

    return jsonify({
        "status": "success",
        "message": "Thank you! Your feedback has been submitted.",
        "feedback": feedback.to_dict()
    }), 201


@feedback_bp.route("/feedback", methods=["GET"])
@permission_required("feedback.view")
def feedback_dashboard():
    return render_template(
        "feedback.html",
        categories=FEEDBACK_CATEGORIES,
        statuses=FEEDBACK_STATUSES,
        can_manage=current_user.role in {
            "restaurant_owner",
            "general_manager",
            "quality_officer",
            "marketing_manager"
        }
    )


@feedback_bp.route("/api/feedback", methods=["GET"])
@permission_required("feedback.view")
def get_feedback():
    query = Feedback.query

    status = request.args.get("status", "").strip().lower()
    category = request.args.get("category", "").strip()
    search = request.args.get("search", "").strip()

    if status:
        if status not in FEEDBACK_STATUSES:
            return jsonify({
                "status": "error",
                "message": "Invalid feedback status"
            }), 400
        query = query.filter_by(status=status)

    if category:
        if category not in FEEDBACK_CATEGORIES:
            return jsonify({
                "status": "error",
                "message": "Invalid feedback category"
            }), 400
        query = query.filter_by(category=category)

    if search:
        term = f"%{search}%"
        query = query.filter(
            db.or_(
                Feedback.customer_name.ilike(term),
                Feedback.customer_email.ilike(term),
                Feedback.comments.ilike(term)
            )
        )

    feedback_items = query.order_by(
        Feedback.created_at.desc(),
        Feedback.id.desc()
    ).all()

    all_feedback = Feedback.query.all()

    summary = {
        "total": len(all_feedback),
        "average_rating": (
            round(
                sum(item.rating for item in all_feedback) / len(all_feedback),
                1
            )
            if all_feedback else 0
        ),
        "new": sum(item.status == "new" for item in all_feedback),
        "reviewed": sum(item.status == "reviewed" for item in all_feedback),
        "resolved": sum(item.status == "resolved" for item in all_feedback)
    }

    return jsonify({
        "status": "success",
        "feedback": [item.to_dict() for item in feedback_items],
        "summary": summary
    }), 200


@feedback_bp.route("/api/feedback/<int:feedback_id>", methods=["GET"])
@permission_required("feedback.view")
def get_feedback_detail(feedback_id):
    feedback = db.session.get(Feedback, feedback_id)

    if not feedback:
        return jsonify({
            "status": "error",
            "message": "Feedback not found"
        }), 404

    return jsonify({
        "status": "success",
        "feedback": feedback.to_dict()
    }), 200


@feedback_bp.route(
    "/api/feedback/<int:feedback_id>/status",
    methods=["PATCH"]
)
@permission_required("feedback.manage")
def update_feedback_status(feedback_id):
    feedback = db.session.get(Feedback, feedback_id)

    if not feedback:
        return jsonify({
            "status": "error",
            "message": "Feedback not found"
        }), 404

    data = request.get_json(silent=True) or {}
    new_status = str(data.get("status", "")).strip().lower()

    if new_status not in FEEDBACK_STATUSES:
        return jsonify({
            "status": "error",
            "message": "Invalid feedback status"
        }), 400

    feedback.status = new_status
    feedback.reviewed_by = current_user.id
    feedback.updated_at = datetime.utcnow()

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        return jsonify({
            "status": "error",
            "message": "Unable to update feedback"
        }), 500

    return jsonify({
        "status": "success",
        "message": "Feedback status updated",
        "feedback": feedback.to_dict()
    }), 200