from datetime import datetime, timezone

from app.extensions import db


class Feedback(db.Model):
    __tablename__ = "customer_feedback"

    id = db.Column(db.Integer, primary_key=True)

    customer_name = db.Column(db.String(120), nullable=True)
    customer_email = db.Column(db.String(150), nullable=True)

    rating = db.Column(db.Integer, nullable=False)
    category = db.Column(db.String(40), nullable=False)
    comments = db.Column(db.Text, nullable=False)

    status = db.Column(
        db.String(20),
        nullable=False,
        default="new",
        index=True
    )

    reviewed_by = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    reviewer = db.relationship(
        "User",
        foreign_keys=[reviewed_by],
        lazy=True
    )

    def to_dict(self):
        return {
            "id": self.id,
            "customer_name": self.customer_name,
            "customer_email": self.customer_email,
            "rating": self.rating,
            "category": self.category,
            "comments": self.comments,
            "status": self.status,
            "reviewed_by": self.reviewed_by,
            "reviewer_name": (
                self.reviewer.username
                if self.reviewer else None
            ),
            "created_at": (
                self.created_at.isoformat()
                if self.created_at else None
            ),
            "updated_at": (
                self.updated_at.isoformat()
                if self.updated_at else None
            )
        }