import click

from flask import Flask, jsonify
from sqlalchemy import text
from flask_login import current_user

from config import Config
from app.extensions import db, migrate, login_manager


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)

    # Flask-Login configuration
    login_manager.login_view = "auth.login"

    @login_manager.user_loader
    def load_user(user_id):
        from app.models.user import User
        return db.session.get(User, int(user_id))

    @login_manager.unauthorized_handler
    def unauthorized():
        return jsonify({
            "status": "error",
            "message": "Authentication required"
        }), 401

    # Import models so SQLAlchemy and Flask-Migrate can discover them
    from app.models.user import User
    from app.models.employee import Employee
    from app.models.expense import Expense
    from app.models.feedback import Feedback
    from app.models.audit_log import AuditLog
    from app.models.supplier import Supplier
    from app.models.procurement import PurchaseOrder, PurchaseOrderItem

    # Import blueprints
    from app.routes.web import web_bp
    from app.routes.auth import auth_bp
    from app.routes.access import access_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.navigation import navigation_bp

    from app.routes.menu import menu_bp
    from app.routes.tables import tables_bp
    from app.routes.reservations import reservations_bp
    from app.routes.orders import orders_bp
    from app.routes.kitchen import kitchen_bp

    from app.routes.billing import billing_bp
    from app.routes.invoices import invoices_bp
    from app.routes.payments import payments_bp

    from app.routes.inventory import inventory_bp
    from app.routes.forecasting import forecasting_bp
    from app.routes.audit import audit_bp
    from app.routes.suppliers import suppliers_bp
    from app.routes.procurement import procurement_bp

    # Commit 38: Expense management
    from app.routes.expenses import expenses_bp

    # Commit 39: Customer feedback
    from app.routes.feedback import feedback_bp

    # Register blueprints
    app.register_blueprint(web_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(access_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(navigation_bp)

    app.register_blueprint(menu_bp, url_prefix="/api")
    app.register_blueprint(tables_bp, url_prefix="/api")
    app.register_blueprint(reservations_bp, url_prefix="/api")
    app.register_blueprint(orders_bp, url_prefix="/api")
    app.register_blueprint(kitchen_bp, url_prefix="/api")

    app.register_blueprint(billing_bp, url_prefix="/api")
    app.register_blueprint(invoices_bp, url_prefix="/api")
    app.register_blueprint(payments_bp, url_prefix="/api")

    app.register_blueprint(inventory_bp)
    app.register_blueprint(forecasting_bp)
    app.register_blueprint(audit_bp)
    app.register_blueprint(suppliers_bp)
    app.register_blueprint(procurement_bp)

    app.register_blueprint(expenses_bp)
    app.register_blueprint(feedback_bp)

    # Health check
    @app.route("/health", methods=["GET"])
    def health():
        return jsonify({
            "status": "success",
            "message": "ServeWise application is running"
        }), 200

    # Database health check
    @app.route("/health/database", methods=["GET"])
    def database_health():
        try:
            db.session.execute(text("SELECT 1"))
            return jsonify({
                "status": "success",
                "database": "connected"
            }), 200
        except Exception:
            db.session.rollback()
            return jsonify({
                "status": "error",
                "database": "disconnected"
            }), 503

    # Create administrator command
    @app.cli.command("create-admin")
    @click.option("--username", prompt=True)
    @click.option("--email", prompt=True)
    @click.password_option()
    def create_admin(username, email, password):
        """Create a restaurant administrator account."""

        from app.models.user import User

        existing_user = User.query.filter(
            (User.username == username) |
            (User.email == email)
        ).first()

        if existing_user:
            click.echo("A user with that username or email already exists.")
            return

        admin = User(
            username=username,
            email=email,
            role="restaurant_owner",
            is_active=True
        )
        admin.set_password(password)

        try:
            db.session.add(admin)
            db.session.commit()
            click.echo("Restaurant administrator created successfully.")
        except Exception as error:
            db.session.rollback()
            click.echo(f"Unable to create administrator: {error}")

    return app