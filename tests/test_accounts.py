from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_get_accounts_without_token():
    response = client.get("/accounts")
    assert response.status_code == 401



def test_create_account_without_token():
    response = client.post("/accounts", json={"name": "Main Account"})
    assert response.status_code == 401


def test_get_single_account_without_token():
    response = client.get("/accounts/1")
    assert response.status_code == 401

def test_create_account_authenticated():
    response = client.post("/signup", json={
        "username": "zura",
        "email": "zura.integration@example.com",
        "password": "StrongPassword123!",
    })

    assert response.status_code == 201

    response1 = client.post("/login",
        data={
            "username": "zura.integration@example.com",
            "password": "StrongPassword123!",
        })
    assert response1.status_code == 200


    token = response1.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}


    response2 = client.post(
         "/accounts",
         json={"name": "Main Account"},
         headers=headers
    )
    assert response2.status_code == 201
    assert response2.json()["name"] == "Main Account"
    assert response2.json()["balance"] == "0.00"
    assert response2.json()["owner_id"] == response.json()["id"]

