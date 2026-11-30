import unittest
from datetime import date

from app import create_app
from app.extensions import db
from app.models import User
from app.models.expense import Expense


class ExpenseManagementTests(unittest.TestCase):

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

        self.owner = User(
            username="expenseowner",
            email="expenseowner@example.com",
            role="restaurant_owner",
            is_active=True
        )
        self.owner.set_password("TestPassword123")

        self.manager = User(
            username="expensemanager",
            email="expensemanager@example.com",
            role="general_manager",
            is_active=True
        )
        self.manager.set_password("TestPassword123")

        self.accountant = User(
            username="expenseaccountant",
            email="expenseaccountant@example.com",
            role="accountant",
            is_active=True
        )
        self.accountant.set_password("TestPassword123")

        db.session.add_all([self.owner, self.manager, self.accountant])
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()

    def login(self, username):
        return self.client.post(
            "/auth/login",
            json={
                "username": username,
                "password": "TestPassword123"
            }
        )

    def sample_expense(self):
        return {
            "title": "Electricity Bill",
            "category": "Utilities",
            "amount": 2500,
            "payment_method": "UPI",
            "expense_date": date.today().isoformat(),
            "vendor": "Electricity Department",
            "description": "Monthly electricity payment"
        }

    def test_owner_can_create_expense(self):
        self.login("expenseowner")

        response = self.client.post(
            "/api/expenses",
            json=self.sample_expense()
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.get_json()["expense"]["title"],
            "Electricity Bill"
        )

    def test_accountant_can_create_expense(self):
        self.login("expenseaccountant")

        response = self.client.post(
            "/api/expenses",
            json=self.sample_expense()
        )

        self.assertEqual(response.status_code, 201)

    def test_manager_cannot_create_expense(self):
        self.login("expensemanager")

        response = self.client.post(
            "/api/expenses",
            json=self.sample_expense()
        )

        self.assertEqual(response.status_code, 403)

    def test_expenses_can_be_listed(self):
        self.login("expenseowner")

        self.client.post(
            "/api/expenses",
            json=self.sample_expense()
        )

        response = self.client.get("/api/expenses")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.get_json()["expenses"]), 1)

    def test_invalid_amount_is_rejected(self):
        self.login("expenseowner")

        data = self.sample_expense()
        data["amount"] = -100

        response = self.client.post("/api/expenses", json=data)

        self.assertEqual(response.status_code, 400)

    def test_invalid_category_is_rejected(self):
        self.login("expenseowner")

        data = self.sample_expense()
        data["category"] = "Invalid Category"

        response = self.client.post("/api/expenses", json=data)

        self.assertEqual(response.status_code, 400)

    def test_expense_can_be_updated(self):
        self.login("expenseowner")

        created = self.client.post(
            "/api/expenses",
            json=self.sample_expense()
        )
        expense_id = created.get_json()["expense"]["id"]

        data = self.sample_expense()
        data["amount"] = 3000

        response = self.client.put(
            f"/api/expenses/{expense_id}",
            json=data
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["expense"]["amount"], 3000.0)

    def test_expense_can_be_deleted(self):
        self.login("expenseowner")

        created = self.client.post(
            "/api/expenses",
            json=self.sample_expense()
        )
        expense_id = created.get_json()["expense"]["id"]

        response = self.client.delete(
            f"/api/expenses/{expense_id}"
        )

        self.assertEqual(response.status_code, 200)

        expense = db.session.get(Expense, expense_id)
        self.assertFalse(expense.is_active)

    def test_manager_can_view_expenses(self):
        self.login("expensemanager")

        response = self.client.get("/api/expenses")

        self.assertEqual(response.status_code, 200)

    def test_unauthenticated_user_cannot_view_expenses(self):
        response = self.client.get("/api/expenses")

        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main(verbosity=2)