import pytest


@pytest.mark.django_db
def test_register_login_and_me(api_client):
    resp = api_client.post(
        "/api/auth/register/",
        {"username": "carol", "email": "carol@example.com", "password": "V3ry-strong-pw"},
        format="json",
    )
    assert resp.status_code == 201
    assert "password" not in resp.data

    resp = api_client.post("/api/auth/token/", {"username": "carol", "password": "V3ry-strong-pw"}, format="json")
    assert resp.status_code == 200
    token = resp.data["access"]

    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    resp = api_client.get("/api/auth/me/")
    assert resp.status_code == 200
    assert resp.data["username"] == "carol"


@pytest.mark.django_db
def test_register_rejects_weak_password(api_client):
    resp = api_client.post("/api/auth/register/", {"username": "dave", "password": "123"}, format="json")
    assert resp.status_code == 400
    assert "password" in resp.data


@pytest.mark.django_db
def test_me_requires_auth(api_client):
    assert api_client.get("/api/auth/me/").status_code == 401
