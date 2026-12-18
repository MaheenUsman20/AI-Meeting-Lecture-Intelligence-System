import io
import logging
import re
import wave

from fastapi.testclient import TestClient


def register(
    client: TestClient,
    email: str = "ada@example.com",
    password: str = "lecture12",
    name: str = "Ada Lovelace",
):
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": password},
    )
    assert response.status_code == 201, response.text
    return response.json()


def auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def silent_wav() -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(16000)
        handle.writeframes(b"\x00\x00" * 1600)
    return buffer.getvalue()


def test_register_login_and_me(client: TestClient):
    created = register(client)
    assert created["user"]["email"] == "ada@example.com"
    me = client.get("/api/v1/auth/me", headers=auth_header(created["access_token"]))
    assert me.status_code == 200
    assert me.json()["full_name"] == "Ada Lovelace"

    rejected = client.post("/api/v1/auth/login", json={"email": "ada@example.com", "password": "wrongpass1"})
    assert rejected.status_code == 401

    signed_in = client.post("/api/v1/auth/login", json={"email": "Ada@Example.com", "password": "lecture12"})
    assert signed_in.status_code == 200


def test_duplicate_email_and_weak_password(client: TestClient):
    register(client)
    duplicate = client.post(
        "/api/v1/auth/register",
        json={"email": "ada@example.com", "full_name": "Ada", "password": "lecture12"},
    )
    assert duplicate.status_code == 409
    weak = client.post(
        "/api/v1/auth/register",
        json={"email": "new@example.com", "full_name": "New User", "password": "password"},
    )
    assert weak.status_code == 422


def test_password_reset_and_refresh(client: TestClient, caplog):
    created = register(client)
    unknown = client.post("/api/v1/auth/forgot-password", json={"email": "missing@example.com"})
    assert unknown.status_code == 200

    with caplog.at_level(logging.INFO):
        known = client.post("/api/v1/auth/forgot-password", json={"email": "ada@example.com"})
    assert known.status_code == 200
    match = re.search(r"token=([A-Za-z0-9_\-]+)", caplog.text)
    assert match is not None
    token = match.group(1)

    reset = client.post("/api/v1/auth/reset-password", json={"token": token, "password": "notes1234"})
    assert reset.status_code == 200
    reused = client.post("/api/v1/auth/reset-password", json={"token": token, "password": "notes1234"})
    assert reused.status_code == 400

    old_login = client.post("/api/v1/auth/login", json={"email": "ada@example.com", "password": "lecture12"})
    assert old_login.status_code == 401
    new_login = client.post("/api/v1/auth/login", json={"email": "ada@example.com", "password": "notes1234"})
    assert new_login.status_code == 200

    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": new_login.json()["refresh_token"]})
    assert refreshed.status_code == 200
    stale = client.post("/api/v1/auth/refresh", json={"refresh_token": new_login.json()["refresh_token"]})
    assert stale.status_code == 401

    logout = client.post("/api/v1/auth/logout", json={"refresh_token": refreshed.json()["refresh_token"]})
    assert logout.status_code == 200
    after_logout = client.post("/api/v1/auth/refresh", json={"refresh_token": refreshed.json()["refresh_token"]})
    assert after_logout.status_code == 401
    assert created["access_token"]


def test_change_password_and_profile(client: TestClient):
    created = register(client)
    headers = auth_header(created["access_token"])
    renamed = client.patch("/api/v1/users/me", headers=headers, json={"full_name": "Ada Byron"})
    assert renamed.status_code == 200
    assert renamed.json()["full_name"] == "Ada Byron"

    wrong = client.post(
        "/api/v1/users/me/change-password",
        headers=headers,
        json={"current_password": "nope1234", "new_password": "changed12"},
    )
    assert wrong.status_code == 400
    changed = client.post(
        "/api/v1/users/me/change-password",
        headers=headers,
        json={"current_password": "lecture12", "new_password": "changed12"},
    )
    assert changed.status_code == 200
    relogin = client.post("/api/v1/auth/login", json={"email": "ada@example.com", "password": "changed12"})
    assert relogin.status_code == 200
