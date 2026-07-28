"""
API tests run against an in-memory SQLite DB (via dependency override) so
they're fast and need no external services. Jenkins runs this stage on
every push before a Docker image is ever built.
"""
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app

SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_create_member():
    resp = client.post(
        "/members/", json={"name": "Asha Rao", "email": "asha@example.com"}
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["tier"] == "bronze"
    assert data["points_balance"] == 0


def test_duplicate_email_rejected():
    client.post("/members/", json={"name": "Dupe One", "email": "dupe@example.com"})
    resp = client.post(
        "/members/", json={"name": "Dupe Two", "email": "dupe@example.com"}
    )
    assert resp.status_code == 400


def test_earn_and_redeem_flow():
    member_resp = client.post(
        "/members/", json={"name": "Vik Sharma", "email": "vik@example.com"}
    )
    member_id = member_resp.json()["id"]

    reward_resp = client.post(
        "/rewards/",
        json={"name": "Free Coffee", "category": "food", "points_cost": 50},
    )
    assert reward_resp.status_code == 201
    reward_id = reward_resp.json()["id"]

    earn_resp = client.post(
        "/transactions/earn",
        json={"member_id": member_id, "amount_spent": 100, "description": "Order #123"},
    )
    assert earn_resp.status_code == 201
    assert earn_resp.json()["points"] == 100

    redeem_resp = client.post(
        "/transactions/redeem", json={"member_id": member_id, "reward_id": reward_id}
    )
    assert redeem_resp.status_code == 201

    member = client.get(f"/members/{member_id}").json()
    assert member["points_balance"] == 50


def test_redeem_insufficient_points():
    member_resp = client.post(
        "/members/", json={"name": "Low Balance", "email": "low@example.com"}
    )
    member_id = member_resp.json()["id"]

    reward_resp = client.post(
        "/rewards/",
        json={"name": "Expensive Item", "category": "gear", "points_cost": 10000},
    )
    reward_id = reward_resp.json()["id"]

    resp = client.post(
        "/transactions/redeem", json={"member_id": member_id, "reward_id": reward_id}
    )
    assert resp.status_code == 400


def test_tier_upgrades_with_lifetime_points():
    member_resp = client.post(
        "/members/", json={"name": "Big Spender", "email": "big@example.com"}
    )
    member_id = member_resp.json()["id"]

    client.post(
        "/transactions/earn", json={"member_id": member_id, "amount_spent": 2500}
    )

    member = client.get(f"/members/{member_id}").json()
    assert member["tier"] == "gold"


def test_recommend_cold_start():
    member_resp = client.post(
        "/members/", json={"name": "New Member", "email": "new@example.com"}
    )
    member_id = member_resp.json()["id"]

    client.post(
        "/transactions/earn", json={"member_id": member_id, "amount_spent": 200}
    )
    client.post(
        "/rewards/", json={"name": "Mug", "category": "gear", "points_cost": 30}
    )
    client.post(
        "/rewards/", json={"name": "Notebook", "category": "gear", "points_cost": 150}
    )

    resp = client.get(f"/members/{member_id}/recommend")
    assert resp.status_code == 200
    assert "reward" in resp.json()


def test_recommend_no_affordable_rewards():
    member_resp = client.post(
        "/members/", json={"name": "Broke Member", "email": "broke@example.com"}
    )
    member_id = member_resp.json()["id"]

    resp = client.get(f"/members/{member_id}/recommend")
    assert resp.status_code == 404
