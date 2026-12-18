from fastapi.testclient import TestClient

from tests.test_auth import auth_header, register, silent_wav


def test_upload_lists_dashboard_and_deletes(client: TestClient):
    created = register(client)
    headers = auth_header(created["access_token"])
    uploaded = client.post(
        "/api/v1/recordings/upload",
        headers=headers,
        data={"title": "Morning lecture", "description": "Week one", "recording_type": "lecture", "consent": "true"},
        files={"file": ("lecture.wav", silent_wav(), "audio/wav")},
    )
    assert uploaded.status_code == 201, uploaded.text
    body = uploaded.json()
    assert body["status"] == "uploaded"
    assert body["duration_seconds"] is not None
    assert body["duration_seconds"] > 0
    recording_id = body["id"]

    listing = client.get("/api/v1/recordings", headers=headers)
    assert listing.status_code == 200
    assert listing.json()["total"] == 1

    dashboard = client.get("/api/v1/analytics/dashboard", headers=headers)
    assert dashboard.status_code == 200
    stats = dashboard.json()
    assert stats["total_recordings"] == 1
    assert stats["total_summaries"] == 0
    assert stats["processing_count"] == 0
    assert stats["recordings_by_type"][0]["recording_type"] == "lecture"

    media = client.post(f"/api/v1/recordings/{recording_id}/media-token", headers=headers)
    assert media.status_code == 200
    streamed = client.get(f"/api/v1/recordings/{recording_id}/media", params={"access_token": media.json()["token"]})
    assert streamed.status_code == 200
    assert streamed.content.startswith(b"RIFF")

    removed = client.delete(f"/api/v1/recordings/{recording_id}", headers=headers)
    assert removed.status_code == 200
    missing = client.get(f"/api/v1/recordings/{recording_id}", headers=headers)
    assert missing.status_code == 404


def test_rejects_invalid_uploads(client: TestClient):
    created = register(client)
    headers = auth_header(created["access_token"])
    executable = client.post(
        "/api/v1/recordings/upload",
        headers=headers,
        data={"title": "Nope", "recording_type": "meeting", "consent": "true"},
        files={"file": ("notes.exe", b"MZ-not-audio", "application/octet-stream")},
    )
    assert executable.status_code == 400

    disguised = client.post(
        "/api/v1/recordings/upload",
        headers=headers,
        data={"title": "Nope", "recording_type": "meeting", "consent": "true"},
        files={"file": ("notes.mp3", b"this is not audio", "audio/mpeg")},
    )
    assert disguised.status_code == 400

    no_consent = client.post(
        "/api/v1/recordings/upload",
        headers=headers,
        data={"title": "Lecture", "recording_type": "lecture", "consent": "false"},
        files={"file": ("lecture.wav", silent_wav(), "audio/wav")},
    )
    assert no_consent.status_code == 400


def test_user_isolation(client: TestClient):
    owner = register(client, email="owner@example.com")
    other = register(client, email="other@example.com", name="Other Person")
    uploaded = client.post(
        "/api/v1/recordings/upload",
        headers=auth_header(owner["access_token"]),
        data={"title": "Private meeting", "recording_type": "meeting", "consent": "true"},
        files={"file": ("meeting.wav", silent_wav(), "audio/wav")},
    )
    assert uploaded.status_code == 201, uploaded.text
    recording_id = uploaded.json()["id"]

    hidden = client.get("/api/v1/recordings", headers=auth_header(other["access_token"]))
    assert hidden.json()["total"] == 0
    denied = client.get(f"/api/v1/recordings/{recording_id}", headers=auth_header(other["access_token"]))
    assert denied.status_code == 404
    denied_media = client.get(
        f"/api/v1/recordings/{recording_id}/media",
        headers=auth_header(other["access_token"]),
    )
    assert denied_media.status_code == 404


def test_rejects_hosted_and_private_urls(client: TestClient):
    created = register(client)
    headers = auth_header(created["access_token"])
    youtube = client.post(
        "/api/v1/recordings/from-url",
        headers=headers,
        json={
            "url": "https://www.youtube.com/watch?v=abc123",
            "title": "Lecture",
            "recording_type": "lecture",
            "consent": True,
        },
    )
    assert youtube.status_code == 400
    assert "direct" in youtube.json()["detail"].lower() or "hosted" in youtube.json()["detail"].lower()

    local = client.post(
        "/api/v1/recordings/from-url",
        headers=headers,
        json={
            "url": "http://127.0.0.1/audio.mp3",
            "title": "Lecture",
            "recording_type": "lecture",
            "consent": True,
        },
    )
    assert local.status_code == 400
