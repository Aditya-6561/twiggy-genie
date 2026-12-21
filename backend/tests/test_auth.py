import os
import secrets

import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("JWT_SECRET", secrets.token_urlsafe(48))

from app.main import app
from app.database import Base, get_db


@pytest.fixture
def client():

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    Base.metadata.create_all(engine)

    TestSession = sessionmaker(
        bind=engine,
        expire_on_commit=False
    )

    def override_get_db():

        with TestSession() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    engine.dispose()


def signup_data():

    return {
        "name": "Test User",
        "email": "tester@example.com",
        "password": "TestPassword123!",
        "city": "Bengaluru",
        "address": "Demo address",
        "diet": "veg",
        "allergens": ["peanut"],
        "budget": 500
    }


def test_signup(client):

    response = client.post(
        "/api/auth/signup",
        json=signup_data()
    )

    assert response.status_code == 201
    assert response.json()["diet"] == "veg"
    assert "password_hash" not in response.json()


def test_duplicate_signup(client):

    client.post(
        "/api/auth/signup",
        json=signup_data()
    )

    response = client.post(
        "/api/auth/signup",
        json=signup_data()
    )

    assert response.status_code == 409


def test_login_and_profile(client):

    client.post(
        "/api/auth/signup",
        json=signup_data()
    )

    response = client.post(
        "/api/auth/login",
        json={
            "email": "tester@example.com",
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 200

    token = response.json()["token"]

    profile = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert profile.status_code == 200
    assert profile.json()["email"] == "tester@example.com"


def test_invalid_password(client):

    client.post(
        "/api/auth/signup",
        json=signup_data()
    )

    response = client.post(
        "/api/auth/login",
        json={
            "email": "tester@example.com",
            "password": "WrongPassword"
        }
    )

    assert response.status_code == 401


def test_missing_token(client):

    response = client.get("/api/auth/me")

    assert response.status_code == 401


def test_invalid_token(client):

    response = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer invalid-token"}
    )

    assert response.status_code == 401


def test_eval_user_isolation(client):

    profile = {
        "diet": "jain",
        "allergens": ["gluten"],
        "city": "Mumbai",
        "budget": 400
    }

    first = client.post("/api/eval/token", json=profile)
    second = client.post("/api/eval/token", json=profile)

    assert first.status_code == 200
    assert second.status_code == 200

    user1 = client.get(
        "/api/auth/me",
        headers={
            "Authorization": f"Bearer {first.json()['token']}"
        }
    )

    user2 = client.get(
        "/api/auth/me",
        headers={
            "Authorization": f"Bearer {second.json()['token']}"
        }
    )

    assert user1.status_code == 200
    assert user2.status_code == 200
    assert user1.json()["id"] != user2.json()["id"]
    assert user1.json()["diet"] == "jain"
    assert user2.json()["allergens"] == ["gluten"]


def test_invalid_profile(client):

    response = client.post(
        "/api/eval/token",
        json={
            "diet": "invalid",
            "city": "Mumbai",
            "budget": -500
        }
    )

    assert response.status_code == 422