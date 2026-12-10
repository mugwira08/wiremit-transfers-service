import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import get_db
from app.main import app
from app.models import Base, Customer, Recipient


@pytest.fixture
def client():
    """A test client backed by a fresh in-memory database for every test."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False)

    with TestingSession() as db:
        db.add_all([
            Customer(id=1, full_name="Test One", email="one@example.com"),
            Customer(id=2, full_name="Test Two", email="two@example.com"),
        ])
        db.commit()
        db.add_all([
            Recipient(id=1, customer_id=1, full_name="Recipient One"),
            Recipient(id=2, customer_id=2, full_name="Recipient Two"),
        ])
        db.commit()

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


def make_transfer(client, amount=100, customer=1, recipient=1):
    return client.post(
        "/transfers",
        json={"customerId": customer, "recipientId": recipient, "amount": amount},
    )


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_transfer_calculates_fee_and_total(client):
    response = make_transfer(client, amount=100)
    assert response.status_code == 201
    body = response.json()
    assert body["fee"] == "3.00"
    assert body["total"] == "103.00"
    assert body["status"] == "PENDING"


def test_create_transfer_uses_minimum_fee(client):
    body = make_transfer(client, amount=50).json()
    assert body["fee"] == "2.00"
    assert body["total"] == "52.00"


@pytest.mark.parametrize("amount", [5, 9.99, 1000.01, 5000])
def test_amount_out_of_range_is_rejected(client, amount):
    response = make_transfer(client, amount=amount)
    assert response.status_code == 400
    assert "between 10 and 1000" in str(response.json())


def test_missing_field_is_rejected(client):
    response = client.post("/transfers", json={"customerId": 1, "amount": 100})
    assert response.status_code == 400


def test_non_numeric_amount_is_rejected(client):
    response = make_transfer(client, amount="abc")
    assert response.status_code == 400


def test_unknown_customer_is_rejected(client):
    assert make_transfer(client, customer=999).status_code == 400


def test_recipient_of_another_customer_is_rejected(client):
    # Recipient 2 belongs to customer 2, not customer 1
    response = make_transfer(client, customer=1, recipient=2)
    assert response.status_code == 400
    assert "does not belong" in str(response.json())


def test_get_transfer(client):
    created = make_transfer(client).json()
    response = client.get(f"/transfers/{created['id']}")
    assert response.status_code == 200
    assert response.json()["id"] == created["id"]


def test_get_missing_transfer_returns_404(client):
    assert client.get("/transfers/999").status_code == 404


def test_cancel_pending_transfer(client):
    created = make_transfer(client).json()
    response = client.patch(f"/transfers/{created['id']}/cancel")
    assert response.status_code == 200
    assert response.json()["status"] == "CANCELLED"


def test_cancel_twice_returns_409(client):
    created = make_transfer(client).json()
    client.patch(f"/transfers/{created['id']}/cancel")
    response = client.patch(f"/transfers/{created['id']}/cancel")
    assert response.status_code == 409


def test_cancel_missing_transfer_returns_404(client):
    assert client.patch("/transfers/999/cancel").status_code == 404


def test_list_is_newest_first(client):
    first = make_transfer(client, amount=20).json()
    second = make_transfer(client, amount=30).json()
    response = client.get("/customers/1/transfers")
    assert response.status_code == 200
    ids = [t["id"] for t in response.json()]
    assert ids == [second["id"], first["id"]]


def test_list_status_filter(client):
    keep = make_transfer(client, amount=20).json()
    cancelled = make_transfer(client, amount=30).json()
    client.patch(f"/transfers/{cancelled['id']}/cancel")

    pending = client.get("/customers/1/transfers?status=PENDING").json()
    assert [t["id"] for t in pending] == [keep["id"]]

    only_cancelled = client.get("/customers/1/transfers?status=cancelled").json()
    assert [t["id"] for t in only_cancelled] == [cancelled["id"]]


def test_list_invalid_status_returns_400(client):
    assert client.get("/customers/1/transfers?status=BOGUS").status_code == 400


def test_list_unknown_customer_returns_404(client):
    assert client.get("/customers/999/transfers").status_code == 404