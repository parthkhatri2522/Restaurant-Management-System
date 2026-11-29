import pytest

from app import create_app
from app.extensions import db
from app.models import User


@pytest.fixture
def app():
    application = create_app()

    application.config.update(
        TESTING=True,
        SQLALCHEMY_DATABASE_URI="sqlite://",
        WTF_CSRF_ENABLED=False,
        SECRET_KEY="inventory-test-secret"
    )

    with application.app_context():
        db.create_all()

        manager = User(
            username="inventory_test_manager",
            email="inventory_manager@test.com",
            role="inventory_manager",
            is_active=True
        )
        manager.set_password("testpassword123")

        owner = User(
            username="inventory_test_owner",
            email="inventory_owner@test.com",
            role="restaurant_owner",
            is_active=True
        )
        owner.set_password("testpassword123")

        db.session.add_all([manager, owner])
        db.session.commit()

        yield application

        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def login_as(client, username, password="testpassword123"):
    response = client.post(
        "/auth/login",
        json={
            "username": username,
            "password": password
        }
    )

    assert response.status_code == 200, (
        f"Login failed: {response.status_code} - {response.get_data(as_text=True)}"
    )


def test_inventory_requires_login(client):
    response = client.get("/api/inventory")
    assert response.status_code == 401


def test_inventory_page_loads_for_authorized_user(client):
    login_as(client, "inventory_test_manager")

    response = client.get("/inventory")

    assert response.status_code == 200
    assert b"Inventory Management" in response.data


def test_create_inventory_item(client):
    login_as(client, "inventory_test_manager")

    response = client.post(
        "/api/inventory",
        json={
            "item_name": "Tomatoes",
            "sku": "VEG-001",
            "category": "Vegetables",
            "unit": "kg",
            "quantity": 25,
            "minimum_stock": 5,
            "unit_cost": 30,
            "supplier": "Fresh Farm"
        }
    )

    assert response.status_code == 201
    assert response.json["item"]["item_name"] == "Tomatoes"
    assert response.json["item"]["stock_status"] == "in_stock"


def test_inventory_search_and_summary(client):
    login_as(client, "inventory_test_manager")

    client.post(
        "/api/inventory",
        json={
            "item_name": "Tomatoes",
            "sku": "VEG-002",
            "category": "Vegetables",
            "unit": "kg",
            "quantity": 3,
            "minimum_stock": 5,
            "unit_cost": 30
        }
    )

    response = client.get("/api/inventory?search=Tomatoes")

    assert response.status_code == 200
    assert len(response.json["items"]) == 1
    assert response.json["summary"]["low_stock"] == 1


def test_update_inventory_item(client):
    login_as(client, "inventory_test_manager")

    create_response = client.post(
        "/api/inventory",
        json={
            "item_name": "Rice",
            "sku": "GRA-001",
            "category": "Grains",
            "unit": "kg",
            "quantity": 10,
            "minimum_stock": 2,
            "unit_cost": 60
        }
    )

    assert create_response.status_code == 201
    item_id = create_response.json["item"]["id"]

    response = client.put(
        f"/api/inventory/{item_id}",
        json={"quantity": 20, "unit_cost": 65}
    )

    assert response.status_code == 200
    assert response.json["item"]["quantity"] == 20
    assert response.json["item"]["unit_cost"] == 65


def test_update_stock_quantity(client):
    login_as(client, "inventory_test_manager")

    create_response = client.post(
        "/api/inventory",
        json={
            "item_name": "Milk",
            "sku": "DAI-001",
            "category": "Dairy",
            "unit": "litre",
            "quantity": 10,
            "minimum_stock": 3,
            "unit_cost": 55
        }
    )

    assert create_response.status_code == 201
    item_id = create_response.json["item"]["id"]

    response = client.patch(
        f"/api/inventory/{item_id}/stock",
        json={"quantity": 2}
    )

    assert response.status_code == 200
    assert response.json["item"]["quantity"] == 2
    assert response.json["item"]["stock_status"] == "low_stock"


def test_duplicate_sku_is_rejected(client):
    login_as(client, "inventory_test_manager")

    payload = {
        "item_name": "Potatoes",
        "sku": "VEG-003",
        "category": "Vegetables",
        "unit": "kg",
        "quantity": 10,
        "minimum_stock": 2,
        "unit_cost": 25
    }

    first = client.post("/api/inventory", json=payload)
    second = client.post("/api/inventory", json=payload)

    assert first.status_code == 201
    assert second.status_code == 409


def test_negative_quantity_is_rejected(client):
    login_as(client, "inventory_test_manager")

    response = client.post(
        "/api/inventory",
        json={
            "item_name": "Onions",
            "sku": "VEG-004",
            "category": "Vegetables",
            "unit": "kg",
            "quantity": -5,
            "minimum_stock": 2,
            "unit_cost": 25
        }
    )

    assert response.status_code == 400


def test_owner_can_view_but_cannot_manage_inventory(client):
    login_as(client, "inventory_test_owner")

    view_response = client.get("/api/inventory")

    create_response = client.post(
        "/api/inventory",
        json={
            "item_name": "Flour",
            "sku": "GRA-002",
            "category": "Grains",
            "unit": "kg",
            "quantity": 10,
            "minimum_stock": 2,
            "unit_cost": 40
        }
    )

    assert view_response.status_code == 200
    assert create_response.status_code == 403


def test_missing_inventory_item_returns_404(client):
    login_as(client, "inventory_test_manager")

    response = client.get("/api/inventory/9999")

    assert response.status_code == 404


def test_out_of_stock_status(client):
    login_as(client, "inventory_test_manager")

    response = client.post(
        "/api/inventory",
        json={
            "item_name": "Butter",
            "sku": "DAI-002",
            "category": "Dairy",
            "unit": "kg",
            "quantity": 0,
            "minimum_stock": 4,
            "unit_cost": 200
        }
    )

    assert response.status_code == 201
    assert response.json["item"]["stock_status"] == "out_of_stock"