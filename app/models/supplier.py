from datetime import datetime

from app.extensions import db


class Supplier(db.Model):
    __tablename__ = "suppliers"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    contact_person = db.Column(db.String(120))
    email = db.Column(db.String(120))
    phone = db.Column(db.String(30))
    address = db.Column(db.Text)
    tax_number = db.Column(db.String(50))
    notes = db.Column(db.Text)

    is_active = db.Column(db.Boolean, nullable=False, default=True)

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

    purchase_orders = db.relationship(
        "PurchaseOrder",
        back_populates="supplier"
    )

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "contact_person": self.contact_person or "",
            "email": self.email or "",
            "phone": self.phone or "",
            "address": self.address or "",
            "tax_number": self.tax_number or "",
            "notes": self.notes or "",
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }