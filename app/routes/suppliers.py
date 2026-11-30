from flask import Blueprint, jsonify, request
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.extensions import db
from app.models.supplier import Supplier
from app.permissions import permission_required


suppliers_bp = Blueprint("suppliers", __name__)


@suppliers_bp.route("/api/suppliers", methods=["GET"])
@permission_required("suppliers.view")
def get_suppliers():
    search = request.args.get("search", "").strip()

    query = Supplier.query.filter_by(is_active=True)

    if search:
        pattern = f"%{search}%"
        query = query.filter(
            db.or_(
                Supplier.name.ilike(pattern),
                Supplier.contact_person.ilike(pattern),
                Supplier.email.ilike(pattern),
                Supplier.phone.ilike(pattern)
            )
        )

    suppliers = query.order_by(Supplier.name.asc()).all()

    return jsonify({
        "status": "success",
        "suppliers": [supplier.to_dict() for supplier in suppliers],
        "total": len(suppliers)
    }), 200


@suppliers_bp.route("/api/suppliers/<int:supplier_id>", methods=["GET"])
@permission_required("suppliers.view")
def get_supplier(supplier_id):
    supplier = db.session.get(Supplier, supplier_id)

    if not supplier or not supplier.is_active:
        return jsonify({
            "status": "error",
            "message": "Supplier not found"
        }), 404

    return jsonify({
        "status": "success",
        "supplier": supplier.to_dict()
    }), 200


@suppliers_bp.route("/api/suppliers", methods=["POST"])
@permission_required("suppliers.manage")
def create_supplier():
    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()

    if not name:
        return jsonify({
            "status": "error",
            "message": "Supplier name is required"
        }), 400

    email = str(data.get("email", "")).strip()
    phone = str(data.get("phone", "")).strip()

    if email and "@" not in email:
        return jsonify({
            "status": "error",
            "message": "Enter a valid email address"
        }), 400

    if Supplier.query.filter(
        db.func.lower(Supplier.name) == name.lower()
    ).first():
        return jsonify({
            "status": "error",
            "message": "A supplier with this name already exists"
        }), 409

    supplier = Supplier(
        name=name,
        contact_person=str(data.get("contact_person", "")).strip(),
        email=email,
        phone=phone,
        address=str(data.get("address", "")).strip(),
        tax_number=str(data.get("tax_number", "")).strip(),
        notes=str(data.get("notes", "")).strip()
    )

    db.session.add(supplier)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({
            "status": "error",
            "message": "Supplier already exists"
        }), 409
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({
            "status": "error",
            "message": "Unable to create supplier"
        }), 500

    return jsonify({
        "status": "success",
        "message": "Supplier created successfully",
        "supplier": supplier.to_dict()
    }), 201


@suppliers_bp.route("/api/suppliers/<int:supplier_id>", methods=["PUT"])
@permission_required("suppliers.manage")
def update_supplier(supplier_id):
    supplier = db.session.get(Supplier, supplier_id)

    if not supplier or not supplier.is_active:
        return jsonify({
            "status": "error",
            "message": "Supplier not found"
        }), 404

    data = request.get_json(silent=True) or {}

    if "name" in data:
        name = str(data["name"]).strip()

        if not name:
            return jsonify({
                "status": "error",
                "message": "Supplier name cannot be empty"
            }), 400

        duplicate = Supplier.query.filter(
            db.func.lower(Supplier.name) == name.lower(),
            Supplier.id != supplier.id
        ).first()

        if duplicate:
            return jsonify({
                "status": "error",
                "message": "A supplier with this name already exists"
            }), 409

        supplier.name = name

    for field in (
        "contact_person",
        "email",
        "phone",
        "address",
        "tax_number",
        "notes"
    ):
        if field in data:
            value = str(data[field]).strip()

            if field == "email" and value and "@" not in value:
                return jsonify({
                    "status": "error",
                    "message": "Enter a valid email address"
                }), 400

            setattr(supplier, field, value)

    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({
            "status": "error",
            "message": "Unable to update supplier"
        }), 500

    return jsonify({
        "status": "success",
        "message": "Supplier updated successfully",
        "supplier": supplier.to_dict()
    }), 200


@suppliers_bp.route("/api/suppliers/<int:supplier_id>", methods=["DELETE"])
@permission_required("suppliers.manage")
def deactivate_supplier(supplier_id):
    supplier = db.session.get(Supplier, supplier_id)

    if not supplier or not supplier.is_active:
        return jsonify({
            "status": "error",
            "message": "Supplier not found"
        }), 404

    supplier.is_active = False

    db.session.commit()

    return jsonify({
        "status": "success",
        "message": "Supplier deactivated successfully"
    }), 200