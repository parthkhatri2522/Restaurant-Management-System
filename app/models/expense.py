from datetime import datetime
from app.extensions import db


class Expense(db.Model):
    __tablename__ = "expenses"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text)
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    payment_method = db.Column(db.String(40), nullable=False)
    expense_date = db.Column(db.Date, nullable=False)

    reference_number = db.Column(db.String(100))
    vendor = db.Column(db.String(120))

    created_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )

    is_active = db.Column(db.Boolean, default=True, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "category": self.category,
            "description": self.description or "",
            "amount": float(self.amount or 0),
            "payment_method": self.payment_method,
            "expense_date": self.expense_date.isoformat(),
            "reference_number": self.reference_number or "",
            "vendor": self.vendor or "",
            "created_by": self.created_by,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }