from datetime import datetime
from decimal import Decimal, InvalidOperation
from uuid import uuid4

from flask import Blueprint, jsonify, request
from flask_login import current_user
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models.supplier import Supplier
from app.models.procurement import PurchaseOrder, PurchaseOrderItem
from app.models.inventory import InventoryItem
from app.permissions import permission_required


procurement_bp = Blueprint("procurement", __name__)

VALID_STATUSES = {"draft", "ordered", "received", "cancelled"}


@procurement_bp.route("/api/procurement/orders", methods=["GET"])
@permission_required("procurement.view")
def get_purchase_orders():
    status = request.args.get("status", "").strip()

    query = PurchaseOrder.query

    if status:
        if status not in VALID_STATUSES:
            return jsonify({
                "status": "error",
                "message": "Invalid purchase order status"
            }), 400

        query = query.filter_by(status=status)

    orders = query.order_by(
        PurchaseOrder.created_at.desc()
    ).all()

    return jsonify({
        "status": "success",
        "orders": [order.to_dict() for order in orders],
        "total": len(orders)
    }), 200


@procurement_bp.route("/api/procurement/orders/<int:order_id>", methods=["GET"])
@permission_required("procurement.view")
def get_purchase_order(order_id):
    order = db.session.get(PurchaseOrder, order_id)

    if not order:
        return jsonify({
            "status": "error",
            "message": "Purchase order not found"
        }), 404

    return jsonify({
        "status": "success",
        "order": order.to_dict()
    }), 200


@procurement_bp.route("/api/procurement/orders", methods=["POST"])
@permission_required("procurement.manage")
def create_purchase_order():
    data = request.get_json(silent=True) or {}

    supplier_id = data.get("supplier_id")
    items_data = data.get("items")

    if not supplier_id or not isinstance(items_data, list) or not items_data:
        return jsonify({
            "status": "error",
            "message": "Supplier and at least one order item are required"
        }), 400

    try:
        supplier_id = int(supplier_id)
    except (TypeError, ValueError):
        return jsonify({
            "status": "error",
            "message": "Invalid supplier ID"
        }), 400

    supplier = db.session.get(Supplier, supplier_id)

    if not supplier or not supplier.is_active:
        return jsonify({
            "status": "error",
            "message": "Active supplier not found"
        }), 404

    order = PurchaseOrder(
        order_number=f"PO-{datetime.now().strftime('%Y%m%d')}-{uuid4().hex[:6].upper()}",
        supplier_id=supplier.id,
        status="draft",
        notes=str(data.get("notes", "")).strip(),
        created_by=current_user.id
    )

    total = Decimal("0.00")
    validated_items = []

    for entry in items_data:
        if not isinstance(entry, dict):
            return jsonify({
                "status": "error",
                "message": "Each order item must be an object"
            }), 400

        try:
            inventory_id = int(entry.get("inventory_item_id"))
            quantity = Decimal(str(entry.get("quantity")))
            unit_cost = Decimal(str(entry.get("unit_cost")))
        except (TypeError, ValueError, InvalidOperation):
            return jsonify({
                "status": "error",
                "message": "Invalid inventory item, quantity or unit cost"
            }), 400

        if (
            not quantity.is_finite()
            or not unit_cost.is_finite()
            or quantity <= 0
            or unit_cost < 0
        ):
            return jsonify({
                "status": "error",
                "message": "Quantity must be positive and unit cost cannot be negative"
            }), 400

        inventory_item = db.session.get(InventoryItem, inventory_id)

        if not inventory_item or not inventory_item.is_active:
            return jsonify({
                "status": "error",
                "message": f"Active inventory item {inventory_id} not found"
            }), 404

        line_total = (quantity * unit_cost).quantize(Decimal("0.01"))
        total += line_total

        validated_items.append(
            PurchaseOrderItem(
                inventory_item_id=inventory_item.id,
                quantity=float(quantity),
                unit_cost=unit_cost,
                line_total=line_total
            )
        )

    order.total_amount = total
    order.items.extend(validated_items)

    db.session.add(order)

    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({
            "status": "error",
            "message": "Unable to create purchase order"
        }), 500

    return jsonify({
        "status": "success",
        "message": "Purchase order created successfully",
        "order": order.to_dict()
    }), 201


@procurement_bp.route(
    "/api/procurement/orders/<int:order_id>/status",
    methods=["PATCH"]
)
@permission_required("procurement.manage")
def update_purchase_order_status(order_id):
    order = db.session.get(PurchaseOrder, order_id)

    if not order:
        return jsonify({
            "status": "error",
            "message": "Purchase order not found"
        }), 404

    data = request.get_json(silent=True) or {}
    new_status = str(data.get("status", "")).strip().lower()

    if new_status not in VALID_STATUSES:
        return jsonify({
            "status": "error",
            "message": "Invalid purchase order status"
        }), 400

    if order.status in {"received", "cancelled"}:
        return jsonify({
            "status": "error",
            "message": "This purchase order can no longer be changed"
        }), 409

    allowed_transitions = {
        "draft": {"ordered", "cancelled"},
        "ordered": {"received", "cancelled"}
    }

    if new_status not in allowed_transitions.get(order.status, set()):
        return jsonify({
            "status": "error",
            "message": f"Cannot change status from {order.status} to {new_status}"
        }), 409

    try:
        if new_status == "received":
            for order_item in order.items:
                inventory_item = db.session.get(
                    InventoryItem,
                    order_item.inventory_item_id
                )

                if not inventory_item or not inventory_item.is_active:
                    db.session.rollback()
                    return jsonify({
                        "status": "error",
                        "message": "An inventory item in this order is unavailable"
                    }), 409

                inventory_item.quantity += order_item.quantity
                inventory_item.unit_cost = order_item.unit_cost
                inventory_item.supplier = order.supplier.name

            order.received_at = datetime.utcnow()

        order.status = new_status
        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({
            "status": "error",
            "message": "Unable to update purchase order"
        }), 500

    return jsonify({
        "status": "success",
        "message": "Purchase order status updated successfully",
        "order": order.to_dict()
    }), 200