import unittest

from app import create_app
from app.extensions import db
from app.models import User
from app.models.audit_log import AuditLog


class AuditLogTests(unittest.TestCase):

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
            username="auditowner",
            email="auditowner@example.com",
            role="restaurant_owner",
            is_active=True
        )
        self.owner.set_password("TestPassword123")

        self.cashier = User(
            username="auditcashier",
            email="auditcashier@example.com",
            role="cashier",
            is_active=True
        )
        self.cashier.set_password("TestPassword123")

        db.session.add_all([self.owner, self.cashier])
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

    def test_successful_login_creates_audit_log(self):
        response = self.login("auditowner")

        self.assertEqual(response.status_code, 200)

        log = AuditLog.query.filter_by(action="LOGIN").first()

        self.assertIsNotNone(log)
        self.assertEqual(log.username, "auditowner")
        self.assertEqual(log.role, "restaurant_owner")

    def test_logout_creates_audit_log(self):
        self.login("auditowner")

        response = self.client.post("/auth/logout")

        self.assertEqual(response.status_code, 200)

        log = AuditLog.query.filter_by(action="LOGOUT").first()

        self.assertIsNotNone(log)
        self.assertEqual(log.username, "auditowner")

    def test_failed_login_does_not_create_audit_log(self):
        self.client.post(
            "/auth/login",
            json={
                "username": "auditowner",
                "password": "WrongPassword"
            }
        )

        self.assertEqual(AuditLog.query.count(), 0)

    def test_unauthenticated_user_cannot_view_audit_logs(self):
        response = self.client.get("/api/audit-logs")

        self.assertEqual(response.status_code, 401)

    def test_owner_can_view_audit_logs(self):
        self.login("auditowner")

        response = self.client.get("/api/audit-logs")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["status"], "success")

    def test_cashier_cannot_view_audit_logs(self):
        self.login("auditcashier")

        response = self.client.get("/api/audit-logs")

        self.assertEqual(response.status_code, 403)

    def test_audit_log_pagination(self):
        self.login("auditowner")

        response = self.client.get(
            "/api/audit-logs?page=1&per_page=10"
        )

        self.assertEqual(response.status_code, 200)

        pagination = response.get_json()["pagination"]

        self.assertEqual(pagination["page"], 1)
        self.assertEqual(pagination["per_page"], 10)

    def test_invalid_pagination_is_rejected(self):
        self.login("auditowner")

        response = self.client.get(
            "/api/audit-logs?page=0&per_page=10"
        )

        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main(verbosity=2)