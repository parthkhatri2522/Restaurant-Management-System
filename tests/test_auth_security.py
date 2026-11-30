import unittest

from app import create_app
from app.extensions import db
from app.models import User


class AuthenticationSecurityTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config.update(
            TESTING=True,
            SQLALCHEMY_DATABASE_URI="sqlite://",
            WTF_CSRF_ENABLED=False
        )

    def setUp(self):
        self.app_context = self.app.app_context()
        self.app_context.push()

        db.create_all()
        self.client = self.app.test_client()

        user = User(
            username="testuser",
            email="testuser@example.com",
            role="restaurant_owner",
            is_active=True
        )
        user.set_password("TestPassword123")

        db.session.add(user)
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def test_login_with_valid_credentials(self):
        response = self.client.post(
            "/auth/login",
            json={
                "username": "testuser",
                "password": "TestPassword123"
            }
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["status"], "success")

    def test_login_with_missing_credentials(self):
        response = self.client.post(
            "/auth/login",
            json={"username": "testuser"}
        )
        self.assertEqual(response.status_code, 400)

    def test_login_with_invalid_password(self):
        response = self.client.post(
            "/auth/login",
            json={
                "username": "testuser",
                "password": "WrongPassword"
            }
        )
        self.assertEqual(response.status_code, 401)

    def test_login_with_unknown_username(self):
        response = self.client.post(
            "/auth/login",
            json={
                "username": "unknown",
                "password": "TestPassword123"
            }
        )
        self.assertEqual(response.status_code, 401)

    def test_inactive_user_cannot_login(self):
        user = User.query.filter_by(username="testuser").first()
        user.is_active = False
        db.session.commit()

        response = self.client.post(
            "/auth/login",
            json={
                "username": "testuser",
                "password": "TestPassword123"
            }
        )
        self.assertEqual(response.status_code, 403)

    def test_unauthenticated_user_cannot_access_profile(self):
        response = self.client.get("/auth/me")
        self.assertEqual(response.status_code, 401)

    def test_unauthenticated_user_cannot_logout(self):
        response = self.client.post("/auth/logout")
        self.assertEqual(response.status_code, 401)

    def test_authenticated_user_can_access_profile(self):
        self.client.post(
            "/auth/login",
            json={
                "username": "testuser",
                "password": "TestPassword123"
            }
        )

        response = self.client.get("/auth/me")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json()["user"]["username"],
            "testuser"
        )

    def test_authenticated_user_can_logout(self):
        self.client.post(
            "/auth/login",
            json={
                "username": "testuser",
                "password": "TestPassword123"
            }
        )

        response = self.client.post("/auth/logout")
        self.assertEqual(response.status_code, 200)


if __name__ == "__main__":
    unittest.main(verbosity=2)