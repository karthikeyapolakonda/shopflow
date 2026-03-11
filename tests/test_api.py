"""
Basic tests for ShopFlow API.
Run with: pytest tests/ -v
"""
import pytest


def test_placeholder():
    """Placeholder — replace with real tests after setup."""
    assert 1 + 1 == 2


# Example of what a real test looks like:
#
# from fastapi.testclient import TestClient
# from app.main import app
#
# client = TestClient(app)
#
# def test_health():
#     response = client.get("/health")
#     assert response.status_code == 200
#     assert response.json()["status"] == "ok"
#
# def test_register():
#     response = client.post("/auth/register", json={
#         "email": "test@example.com",
#         "full_name": "Test User",
#         "password": "password123"
#     })
#     assert response.status_code == 201
#     assert response.json()["email"] == "test@example.com"
