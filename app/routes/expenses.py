from datetime import date
from decimal import Decimal, InvalidOperation

from flask import Blueprint, jsonify, request, render_template
from flask_login import current_user
from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models.expense import Expense
from app.permissions import permission_required


expenses_bp = Blueprint("expenses", __name__)

EXPENSE_CATEGORIES = [
    "Rent",
    "Salaries",
    "Utilities",
    "Maintenance",
    "Supplies",
    "Marketing",
    "Transportation",
    "Other"
]

PAYMENT_METHODS = [
    "Cash",
    "UPI",
    "Card",
    "Bank Transfer",
    "Cheque"
]


def parse_expense_data(data, existing=None):
    title = str(data.get("title", existing.title if existing else "")).strip()
    category = str(data.get("category", existing.category if existing else "")).strip()
    payment_method = str(
        data.get("payment_method", existing.payment_method if existing else "")
    ).strip()

    if not title:
        raise ValueError("Expense title is required")

    if category not in EXPENSE_CATEGORIES:
        raise ValueError("Invalid expense category")

    if payment_method not in PAYMENT_METHODS:
        raise ValueError("Invalid payment method")

    raw_amount = data.get("amount", existing.amount if existing else None)

    try:
        amount = Decimal(str(raw_amount))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("Enter a valid expense amount")

    if not amount.is_finite() or amount <= 0:
        raise ValueError("Expense amount must be greater than zero")

    raw_date = data.get(
        "expense_date",
        existing.expense_date.isoformat() if existing else None
    )

    try:
        expense_date = date.fromisoformat(str(raw_date))
    except (TypeError, ValueError):
        raise ValueError("Enter a valid expense date in YYYY-MM-DD format")

    return {
        "title": title,
        "category": category,
        "payment_method": payment_method,
        "amount": amount,
        "expense_date": expense_date,
        "description": str(data.get(
            "description", existing.description if existing else ""
        )).strip(),
        "vendor": str(data.get(
            "vendor", existing.vendor if existing else ""
        )).strip(),
        "reference_number": str(data.get(
            "reference_number",
            existing.reference_number if existing else ""
        )).strip()
    }


@expenses_bp.route("/expenses", methods=["GET"])
@permission_required("expenses.view")
def expenses_page():
    return render_template(
        "expenses.html",
        categories=EXPENSE_CATEGORIES,
        payment_methods=PAYMENT_METHODS,
        can_manage=current_user.role in ("restaurant_owner", "accountant")
    )


@expenses_bp.route("/api/expenses", methods=["GET"])
@permission_required("expenses.view")
def get_expenses():
    query = Expense.query.filter_by(is_active=True)

    category = request.args.get("category", "").strip()
    search = request.args.get("search", "").strip()
    start_date = request.args.get("start_date", "").strip()
    end_date = request.args.get("end_date", "").strip()

    if category:
        if category not in EXPENSE_CATEGORIES:
            return jsonify({
                "status": "error",
                "message": "Invalid expense category"
            }), 400
        query = query.filter_by(category=category)

    if search:
        pattern = f"%{search}%"
        query = query.filter(db.or_(
            Expense.title.ilike(pattern),
            Expense.vendor.ilike(pattern),
            Expense.description.ilike(pattern),
            Expense.reference_number.ilike(pattern)
        ))

    try:
        if start_date:
            query = query.filter(
                Expense.expense_date >= date.fromisoformat(start_date)
            )
        if end_date:
            query = query.filter(
                Expense.expense_date <= date.fromisoformat(end_date)
            )
    except ValueError:
        return jsonify({
            "status": "error",
            "message": "Invalid date filter"
        }), 400

    if start_date and end_date and start_date > end_date:
        return jsonify({
            "status": "error",
            "message": "Start date cannot be after end date"
        }), 400

    expenses = query.order_by(
        Expense.expense_date.desc(),
        Expense.id.desc()
    ).all()

    total = sum((expense.amount for expense in expenses), Decimal("0.00"))

    category_totals = db.session.query(
        Expense.category,
        func.sum(Expense.amount)
    ).filter_by(is_active=True)

    if start_date:
        category_totals = category_totals.filter(
            Expense.expense_date >= date.fromisoformat(start_date)
        )
    if end_date:
        category_totals = category_totals.filter(
            Expense.expense_date <= date.fromisoformat(end_date)
        )

    category_totals = category_totals.group_by(Expense.category).all()

    return jsonify({
        "status": "success",
        "expenses": [expense.to_dict() for expense in expenses],
        "summary": {
            "total_expenses": float(total),
            "expense_count": len(expenses),
            "category_totals": {
                category_name: float(amount or 0)
                for category_name, amount in category_totals
            }
        }
    }), 200


@expenses_bp.route("/api/expenses/<int:expense_id>", methods=["GET"])
@permission_required("expenses.view")
def get_expense(expense_id):
    expense = db.session.get(Expense, expense_id)

    if not expense or not expense.is_active:
        return jsonify({
            "status": "error",
            "message": "Expense not found"
        }), 404

    return jsonify({
        "status": "success",
        "expense": expense.to_dict()
    }), 200


@expenses_bp.route("/api/expenses", methods=["POST"])
@permission_required("expenses.manage")
def create_expense():
    data = request.get_json(silent=True) or {}

    try:
        values = parse_expense_data(data)
    except ValueError as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400

    expense = Expense(
        **values,
        created_by=current_user.id
    )

    db.session.add(expense)

    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({
            "status": "error",
            "message": "Unable to save expense"
        }), 500

    return jsonify({
        "status": "success",
        "message": "Expense created successfully",
        "expense": expense.to_dict()
    }), 201


@expenses_bp.route("/api/expenses/<int:expense_id>", methods=["PUT"])
@permission_required("expenses.manage")
def update_expense(expense_id):
    expense = db.session.get(Expense, expense_id)

    if not expense or not expense.is_active:
        return jsonify({
            "status": "error",
            "message": "Expense not found"
        }), 404

    data = request.get_json(silent=True) or {}

    try:
        values = parse_expense_data(data, expense)
    except ValueError as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400

    for field, value in values.items():
        setattr(expense, field, value)

    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({
            "status": "error",
            "message": "Unable to update expense"
        }), 500

    return jsonify({
        "status": "success",
        "message": "Expense updated successfully",
        "expense": expense.to_dict()
    }), 200


@expenses_bp.route("/api/expenses/<int:expense_id>", methods=["DELETE"])
@permission_required("expenses.manage")
def delete_expense(expense_id):
    expense = db.session.get(Expense, expense_id)

    if not expense or not expense.is_active:
        return jsonify({
            "status": "error",
            "message": "Expense not found"
        }), 404

    expense.is_active = False

    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({
            "status": "error",
            "message": "Unable to delete expense"
        }), 500

    return jsonify({
        "status": "success",
        "message": "Expense deleted successfully"
    }), 200