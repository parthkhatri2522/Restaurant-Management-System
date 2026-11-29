from datetime import datetime
from app.extensions import db


class InventoryItem(db.Model):
    __tablename__ = "inventory_items"

    id = db.Column(db.Integer, primary_key=True)

    item_name = db.Column(db.String(120), nullable=False)
    sku = db.Column(db.String(50), unique=True, nullable=False, index=True)
    category = db.Column(db.String(80), nullable=False)
    unit = db.Column(db.String(30), nullable=False)

    quantity = db.Column(db.Float, nullable=False, default=0)
    minimum_stock = db.Column(db.Float, nullable=False, default=0)

    unit_cost = db.Column(db.Numeric(12, 2), nullable=False, default=0)

    supplier = db.Column(db.String(120))
    description = db.Column(db.Text)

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

    @property
    def stock_status(self):
        if self.quantity <= 0:
            return "out_of_stock"

        if self.quantity <= self.minimum_stock:
            return "low_stock"

        return "in_stock"

    def to_dict(self):
        return {
            "id": self.id,
            "item_name": self.item_name,
            "sku": self.sku,
            "category": self.category,
            "unit": self.unit,
            "quantity": self.quantity,
            "minimum_stock": self.minimum_stock,
            "unit_cost": float(self.unit_cost or 0),
            "supplier": self.supplier or "",
            "description": self.description or "",
            "is_active": self.is_active,
            "stock_status": self.stock_status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }