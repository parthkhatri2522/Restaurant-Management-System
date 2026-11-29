from decimal import Decimal, InvalidOperation

from flask import Blueprint, jsonify, request, render_template
from flask_login import login_required, current_user

from app.extensions import db
from app.permissions import permission_required
from app.models.inventory import InventoryItem


inventory_bp = Blueprint("inventory", __name__)


def parse_number(value, field_name, minimum=0):
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError(f"{field_name} must be a valid number")

    if not number.is_finite():
        raise ValueError(f"{field_name} must be a valid number")

    if number < minimum:
        raise ValueError(f"{field_name} cannot be negative")

    return number


# -------------------- INVENTORY PAGE --------------------

@inventory_bp.route("/inventory", methods=["GET"])
@login_required
@permission_required("inventory.view")
def inventory_page():
    can_manage = current_user.role == "inventory_manager"

    return render_template(
        "inventory.html",
        can_manage=can_manage
    )


# -------------------- INVENTORY API --------------------

@inventory_bp.route("/api/inventory", methods=["GET"])
@login_required
@permission_required("inventory.view")
def get_inventory():
    query = InventoryItem.query.filter_by(is_active=True)

    search = request.args.get("search", "").strip()
    category = request.args.get("category", "").strip()
    stock_status = request.args.get("status", "").strip()

    if search:
        pattern = f"%{search}%"
        query = query.filter(
            db.or_(
                InventoryItem.item_name.ilike(pattern),
                InventoryItem.sku.ilike(pattern),
                InventoryItem.category.ilike(pattern),
                InventoryItem.supplier.ilike(pattern)
            )
        )

    if category:
        query = query.filter_by(category=category)

    items = query.order_by(InventoryItem.item_name.asc()).all()

    if stock_status:
        items = [
            item for item in items
            if item.stock_status == stock_status
        ]

    all_items = InventoryItem.query.filter_by(is_active=True).all()

    return jsonify({
        "status": "success",
        "items": [item.to_dict() for item in items],
        "summary": {
            "total_items": len(all_items),
            "low_stock": sum(
                1 for item in all_items
                if item.stock_status == "low_stock"
            ),
            "out_of_stock": sum(
                1 for item in all_items
                if item.stock_status == "out_of_stock"
            ),
            "in_stock": sum(
                1 for item in all_items
                if item.stock_status == "in_stock"
            )
        },
        "categories": sorted({
            item.category for item in all_items
        })
    }), 200


@inventory_bp.route("/api/inventory/<int:item_id>", methods=["GET"])
@login_required
@permission_required("inventory.view")
def get_inventory_item(item_id):
    item = db.session.get(InventoryItem, item_id)

    if not item or not item.is_active:
        return jsonify({
            "status": "error",
            "message": "Inventory item not found"
        }), 404

    return jsonify({
        "status": "success",
        "item": item.to_dict()
    }), 200


@inventory_bp.route("/api/inventory", methods=["POST"])
@login_required
@permission_required("inventory.manage")
def create_inventory_item():
    data = request.get_json() or {}

    item_name = str(data.get("item_name", "")).strip()
    sku = str(data.get("sku", "")).strip()
    category = str(data.get("category", "")).strip()
    unit = str(data.get("unit", "")).strip()

    if not item_name or not sku or not category or not unit:
        return jsonify({
            "status": "error",
            "message": "Item name, SKU, category and unit are required"
        }), 400

    if InventoryItem.query.filter_by(sku=sku).first():
        return jsonify({
            "status": "error",
            "message": "An item with this SKU already exists"
        }), 409

    try:
        quantity = parse_number(
            data.get("quantity", 0),
            "Quantity"
        )
        minimum_stock = parse_number(
            data.get("minimum_stock", 0),
            "Minimum stock"
        )
        unit_cost = parse_number(
            data.get("unit_cost", 0),
            "Unit cost"
        )
    except ValueError as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400

    item = InventoryItem(
        item_name=item_name,
        sku=sku,
        category=category,
        unit=unit,
        quantity=float(quantity),
        minimum_stock=float(minimum_stock),
        unit_cost=unit_cost,
        supplier=str(data.get("supplier", "")).strip(),
        description=str(data.get("description", "")).strip()
    )

    db.session.add(item)

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        return jsonify({
            "status": "error",
            "message": "Unable to save inventory item"
        }), 400

    return jsonify({
        "status": "success",
        "message": "Inventory item created successfully",
        "item": item.to_dict()
    }), 201


@inventory_bp.route("/api/inventory/<int:item_id>", methods=["PUT"])
@login_required
@permission_required("inventory.manage")
def update_inventory_item(item_id):
    item = db.session.get(InventoryItem, item_id)

    if not item or not item.is_active:
        return jsonify({
            "status": "error",
            "message": "Inventory item not found"
        }), 404

    data = request.get_json() or {}

    if "item_name" in data:
        item_name = str(data["item_name"]).strip()
        if not item_name:
            return jsonify({
                "status": "error",
                "message": "Item name cannot be empty"
            }), 400
        item.item_name = item_name

    if "sku" in data:
        sku = str(data["sku"]).strip()

        if not sku:
            return jsonify({
                "status": "error",
                "message": "SKU cannot be empty"
            }), 400

        duplicate = InventoryItem.query.filter(
            InventoryItem.sku == sku,
            InventoryItem.id != item.id
        ).first()

        if duplicate:
            return jsonify({
                "status": "error",
                "message": "An item with this SKU already exists"
            }), 409

        item.sku = sku

    for field in ("category", "unit", "supplier", "description"):
        if field in data:
            value = str(data[field]).strip()

            if field in ("category", "unit") and not value:
                return jsonify({
                    "status": "error",
                    "message": f"{field.replace('_', ' ').title()} cannot be empty"
                }), 400

            setattr(item, field, value)

    try:
        if "quantity" in data:
            item.quantity = float(
                parse_number(data["quantity"], "Quantity")
            )

        if "minimum_stock" in data:
            item.minimum_stock = float(
                parse_number(data["minimum_stock"], "Minimum stock")
            )

        if "unit_cost" in data:
            item.unit_cost = parse_number(
                data["unit_cost"],
                "Unit cost"
            )

    except ValueError as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400

    db.session.commit()

    return jsonify({
        "status": "success",
        "message": "Inventory item updated successfully",
        "item": item.to_dict()
    }), 200


@inventory_bp.route(
    "/api/inventory/<int:item_id>/stock",
    methods=["PATCH"]
)
@login_required
@permission_required("inventory.manage")
def update_inventory_stock(item_id):
    item = db.session.get(InventoryItem, item_id)

    if not item or not item.is_active:
        return jsonify({
            "status": "error",
            "message": "Inventory item not found"
        }), 404

    data = request.get_json() or {}

    if "quantity" not in data:
        return jsonify({
            "status": "error",
            "message": "Quantity is required"
        }), 400

    try:
        quantity = parse_number(data["quantity"], "Quantity")
    except ValueError as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400

    item.quantity = float(quantity)
    db.session.commit()

    return jsonify({
        "status": "success",
        "message": "Stock quantity updated successfully",
        "item": item.to_dict()
    }), 200


@inventory_bp.route(
    "/api/inventory/<int:item_id>",
    methods=["DELETE"]
)
@login_required
@permission_required("inventory.manage")
def deactivate_inventory_item(item_id):
    item = db.session.get(InventoryItem, item_id)

    if not item or not item.is_active:
        return jsonify({
            "status": "error",
            "message": "Inventory item not found"
        }), 404

    item.is_active = False
    db.session.commit()

    return jsonify({
        "status": "success",
        "message": "Inventory item deactivated successfully"
    }), 200