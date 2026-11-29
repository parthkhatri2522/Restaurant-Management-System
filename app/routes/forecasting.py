from collections import defaultdict
from datetime import date, datetime, timedelta

from flask import Blueprint, jsonify, render_template
from flask_login import current_user, login_required

from app.extensions import db
from app.permissions import has_permission
from app.models.restaurant import RestaurantOrder, OrderItem, MenuItem
from app.models.inventory import InventoryItem


forecasting_bp = Blueprint("forecasting", __name__)


def get_forecasting_permissions():
    return {
        "sales": has_permission(current_user.role, "reports.view"),
        "inventory": has_permission(current_user.role, "inventory.view"),
    }


def completed_orders_since(start_date):
    return RestaurantOrder.query.filter(
        RestaurantOrder.status == "completed",
        RestaurantOrder.created_at >= datetime.combine(
            start_date, datetime.min.time()
        )
    ).order_by(RestaurantOrder.created_at.asc()).all()


def build_sales_forecast():
    today = date.today()
    start_date = today - timedelta(days=29)

    orders = completed_orders_since(start_date)

    daily_sales = defaultdict(float)
    weekday_sales = defaultdict(list)
    total_revenue = 0.0

    for order in orders:
        order_date = order.created_at.date()
        revenue = float(order.total_amount or 0)

        daily_sales[order_date] += revenue
        weekday_sales[order_date.weekday()].append(revenue)
        total_revenue += revenue

    historical = []

    for offset in range(30):
        current_date = start_date + timedelta(days=offset)

        historical.append({
            "date": current_date.isoformat(),
            "revenue": round(daily_sales[current_date], 2)
        })

    overall_average = total_revenue / 30 if orders else 0

    forecasts = []

    for offset in range(1, 8):
        forecast_date = today + timedelta(days=offset)
        values = weekday_sales.get(forecast_date.weekday(), [])

        predicted_revenue = (
            sum(values) / len(values)
            if values
            else overall_average
        )

        forecasts.append({
            "date": forecast_date.isoformat(),
            "day": forecast_date.strftime("%A"),
            "predicted_revenue": round(predicted_revenue, 2)
        })

    return {
        "historical": historical,
        "forecast": forecasts,
        "total_revenue": round(total_revenue, 2),
        "completed_orders": len(orders),
        "average_daily_revenue": round(overall_average, 2),
        "forecast_total": round(
            sum(item["predicted_revenue"] for item in forecasts), 2
        ),
        "has_historical_data": bool(orders)
    }


def build_best_sellers():
    start_date = datetime.combine(
        date.today() - timedelta(days=29),
        datetime.min.time()
    )

    results = (
        db.session.query(
            MenuItem.id,
            MenuItem.name,
            db.func.coalesce(db.func.sum(OrderItem.quantity), 0)
        )
        .join(OrderItem, OrderItem.menu_item_id == MenuItem.id)
        .join(
            RestaurantOrder,
            RestaurantOrder.id == OrderItem.order_id
        )
        .filter(
            RestaurantOrder.status == "completed",
            RestaurantOrder.created_at >= start_date
        )
        .group_by(MenuItem.id, MenuItem.name)
        .order_by(db.func.sum(OrderItem.quantity).desc())
        .limit(10)
        .all()
    )

    return [
        {
            "menu_item_id": item_id,
            "name": name,
            "units_sold": int(quantity)
        }
        for item_id, name, quantity in results
    ]


def build_inventory_alerts():
    items = InventoryItem.query.filter_by(is_active=True).all()

    alerts = []

    for item in items:
        if item.quantity <= 0:
            status = "out_of_stock"
        elif item.quantity <= item.minimum_stock:
            status = "low_stock"
        else:
            continue

        alerts.append({
            "id": item.id,
            "item_name": item.item_name,
            "sku": item.sku,
            "category": item.category,
            "quantity": item.quantity,
            "minimum_stock": item.minimum_stock,
            "unit": item.unit,
            "status": status
        })

    alerts.sort(
        key=lambda item: (
            0 if item["status"] == "out_of_stock" else 1,
            item["quantity"]
        )
    )

    return alerts


@forecasting_bp.route("/forecasting", methods=["GET"])
@login_required
def forecasting_page():
    permissions = get_forecasting_permissions()

    if not permissions["sales"] and not permissions["inventory"]:
        return jsonify({
            "status": "error",
            "message": "You do not have permission to access forecasting"
        }), 403

    return render_template(
        "forecasting.html",
        can_view_sales=permissions["sales"],
        can_view_inventory=permissions["inventory"]
    )


@forecasting_bp.route("/api/forecasting", methods=["GET"])
@login_required
def get_forecasting_data():
    permissions = get_forecasting_permissions()

    if not permissions["sales"] and not permissions["inventory"]:
        return jsonify({
            "status": "error",
            "message": "You do not have permission to access forecasting"
        }), 403

    response = {
        "status": "success",
        "permissions": permissions
    }

    if permissions["sales"]:
        response["sales"] = build_sales_forecast()
        response["best_sellers"] = build_best_sellers()

    if permissions["inventory"]:
        response["inventory"] = {
            "alerts": build_inventory_alerts(),
            "total_items": InventoryItem.query.filter_by(
                is_active=True
            ).count()
        }

    return jsonify(response), 200