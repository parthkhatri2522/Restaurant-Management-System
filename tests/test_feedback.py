
import unittest

from app import create_app
from app.extensions import db
from app.models.user import User
from app.models.feedback import Feedback


class FeedbackTests(unittest.TestCase):

    def setUp(self):
        self.app = create_app()
        self.app.config.update(
            TESTING=True,
            SQLALCHEMY_DATABASE_URI="sqlite:///:memory:",
            WTF_CSRF_ENABLED=False
        )

        self.client = self.app.test_client()

        with self.app.app_context():
            db.create_all()

            self.owner = User(
                username="feedback_owner",
                email="owner_feedback@example.com",
                role="restaurant_owner",
                is_active=True
            )
            self.owner.set_password("TestPassword123")

            self.waiter = User(
                username="feedback_waiter",
                email="waiter_feedback@example.com",
                role="waiter",
                is_active=True
            )
            self.waiter.set_password("TestPassword123")

            db.session.add_all([self.owner, self.waiter])
            db.session.commit()

            self.owner_id = self.owner.id
            self.waiter_id = self.waiter.id

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def login_as(self, username):
        return self.client.post(
            "/auth/login",
            json={
                "username": username,
                "password": "TestPassword123"
            }
        )

    def submit_valid_feedback(self):
        return self.client.post(
            "/api/feedback",
            json={
                "customer_name": "Test Customer",
                "customer_email": "customer@example.com",
                "rating": 5,
                "category": "Food",
                "comments": "Excellent food and service."
            }
        )

    def test_customer_can_submit_feedback_without_login(self):
        response = self.submit_valid_feedback()
        self.assertEqual(response.status_code, 201)

        with self.app.app_context():
            self.assertEqual(Feedback.query.count(), 1)

    def test_feedback_page_is_public(self):
        response = self.client.get("/feedback/submit")
        self.assertEqual(response.status_code, 200)

    def test_feedback_rejects_invalid_rating(self):
        response = self.client.post(
            "/api/feedback",
            json={
                "rating": 6,
                "category": "Food",
                "comments": "Good food"
            }
        )
        self.assertEqual(response.status_code, 400)

    def test_feedback_rejects_missing_comments(self):
        response = self.client.post(
            "/api/feedback",
            json={
                "rating": 5,
                "category": "Food",
                "comments": ""
            }
        )
        self.assertEqual(response.status_code, 400)

    def test_feedback_rejects_invalid_category(self):
        response = self.client.post(
            "/api/feedback",
            json={
                "rating": 4,
                "category": "Invalid",
                "comments": "Good service"
            }
        )
        self.assertEqual(response.status_code, 400)

    def test_feedback_rejects_invalid_email(self):
        response = self.client.post(
            "/api/feedback",
            json={
                "customer_email": "not-an-email",
                "rating": 4,
                "category": "Food",
                "comments": "Good food"
            }
        )
        self.assertEqual(response.status_code, 400)

    def test_unauthenticated_staff_list_is_rejected(self):
        response = self.client.get("/api/feedback")
        self.assertIn(response.status_code, (401, 302))

    def test_owner_can_view_feedback(self):
        self.submit_valid_feedback()
        self.login_as("feedback_owner")

        response = self.client.get("/api/feedback")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.get_json()["feedback"]), 1)

    def test_waiter_can_view_feedback(self):
        self.submit_valid_feedback()
        self.login_as("feedback_waiter")

        response = self.client.get("/api/feedback")
        self.assertEqual(response.status_code, 200)

    def test_owner_can_update_feedback_status(self):
        created = self.submit_valid_feedback()
        feedback_id = created.get_json()["feedback"]["id"]

        self.login_as("feedback_owner")

        response = self.client.patch(
            f"/api/feedback/{feedback_id}/status",
            json={"status": "resolved"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json()["feedback"]["status"],
            "resolved"
        )

    def test_waiter_cannot_update_feedback_status(self):
        created = self.submit_valid_feedback()
        feedback_id = created.get_json()["feedback"]["id"]

        self.login_as("feedback_waiter")

        response = self.client.patch(
            f"/api/feedback/{feedback_id}/status",
            json={"status": "resolved"}
        )

        self.assertEqual(response.status_code, 403)

    def test_feedback_can_be_filtered_by_status(self):
        self.submit_valid_feedback()
        self.login_as("feedback_owner")

        response = self.client.get("/api/feedback?status=new")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.get_json()["feedback"]), 1)

    def test_feedback_detail_returns_404_for_missing_record(self):
        self.login_as("feedback_owner")

        response = self.client.get("/api/feedback/9999")
        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()