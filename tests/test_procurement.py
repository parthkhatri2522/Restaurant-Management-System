import unittest
from decimal import Decimal

from app import create_app
from app.extensions import db
from app.models import User
from app.models.inventory import InventoryItem
from app.models.supplier import Supplier
from app.models.procurement import PurchaseOrder


class ProcurementTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config.update(
            TESTING=True,
            SQLALCHEMY_DATABASE_URI="sqlite://",
            WTF_CSRF_ENABLED=False
        )

    def setUp(self):
        self.context = self.app.app_context()
        self.context.push()

        db.create_all()
        self.client = self.app.test_client()

        user = User(
            username="procurementuser",
            email="procurement@example.com",
            role="procurement_manager",
            is_active=True
        )
        user.set_password("TestPassword123")

        self.cashier = User(
            username="procurementcashier",
            email="cashier@example.com",
            role="cashier",
            is_active=True
        )
        self.cashier.set_password("TestPassword123")

        db.session.add_all([user, self.cashier])
        db.session.commit()

        self.inventory_item = InventoryItem(
            item_name="Rice",
            sku="RICE-001",
            category="Grains",
            unit="kg",
            quantity=10,
            minimum_stock=5,
            unit_cost=Decimal("50.00"),
            supplier="Old Supplier",
            is_active=True
        )

        db.session.add(self.inventory_item)
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()

    def login(self, username="procurementuser"):
        return self.client.post(
            "/auth/login",
            json={
                "username": username,
                "password": "TestPassword123"
            }
        )

    def create_supplier(self):
        return self.client.post(
            "/api/suppliers",
            json={
                "name": "Fresh Foods Ltd",
                "contact_person": "John",
                "email": "john@example.com",
                "phone": "9876543210"
            }
        )

    def create_order(self):
        supplier_response = self.create_supplier()
        supplier_id = supplier_response.get_json()["supplier"]["id"]

        return self.client.post(
            "/api/procurement/orders",
            json={
                "supplier_id": supplier_id,
                "notes": "Weekly stock purchase",
                "items": [
                    {
                        "inventory_item_id": self.inventory_item.id,
                        "quantity": 20,
                        "unit_cost": 55
                    }
                ]
            }
        )

    def test_supplier_can_be_created(self):
        self.login()
        response = self.create_supplier()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.get_json()["supplier"]["name"],
            "Fresh Foods Ltd"
        )

    def test_duplicate_supplier_is_rejected(self):
        self.login()
        self.create_supplier()
        response = self.create_supplier()

        self.assertEqual(response.status_code, 409)

    def test_supplier_list_can_be_retrieved(self):
        self.login()
        self.create_supplier()

        response = self.client.get("/api/suppliers")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.get_json()["suppliers"]), 1)

    def test_purchase_order_can_be_created(self):
        self.login()
        response = self.create_order()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.get_json()["order"]["status"], "draft")
        self.assertEqual(response.get_json()["order"]["total_amount"], 1100.0)

    def test_invalid_purchase_quantity_is_rejected(self):
        self.login()
        supplier_response = self.create_supplier()
        supplier_id = supplier_response.get_json()["supplier"]["id"]

        response = self.client.post(
            "/api/procurement/orders",
            json={
                "supplier_id": supplier_id,
                "items": [
                    {
                        "inventory_item_id": self.inventory_item.id,
                        "quantity": -5,
                        "unit_cost": 55
                    }
                ]
            }
        )

        self.assertEqual(response.status_code, 400)

    def test_receiving_order_updates_inventory(self):
        self.login()
        response = self.create_order()
        order_id = response.get_json()["order"]["id"]

        ordered_response = self.client.patch(
            f"/api/procurement/orders/{order_id}/status",
            json={"status": "ordered"}
        )
        self.assertEqual(ordered_response.status_code, 200)

        received_response = self.client.patch(
            f"/api/procurement/orders/{order_id}/status",
            json={"status": "received"}
        )
        self.assertEqual(received_response.status_code, 200)

        db.session.refresh(self.inventory_item)
        self.assertEqual(self.inventory_item.quantity, 30)

    def test_received_order_cannot_be_received_twice(self):
        self.login()
        response = self.create_order()
        order_id = response.get_json()["order"]["id"]

        self.client.patch(
            f"/api/procurement/orders/{order_id}/status",
            json={"status": "ordered"}
        )

        self.client.patch(
            f"/api/procurement/orders/{order_id}/status",
            json={"status": "received"}
        )

        response = self.client.patch(
            f"/api/procurement/orders/{order_id}/status",
            json={"status": "received"}
        )

        self.assertEqual(response.status_code, 409)

        db.session.refresh(self.inventory_item)
        self.assertEqual(self.inventory_item.quantity, 30)

    def test_cashier_cannot_manage_suppliers(self):
        self.login("procurementcashier")

        response = self.client.post(
            "/api/suppliers",
            json={"name": "Unauthorized Supplier"}
        )

        self.assertEqual(response.status_code, 403)

    def test_unauthenticated_user_cannot_view_suppliers(self):
        response = self.client.get("/api/suppliers")
        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main(verbosity=2)