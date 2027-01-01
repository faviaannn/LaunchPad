from io import BytesIO

import app as launchpad


import pytest

@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("RENDER", raising=False)
    launchpad.DB_NAME = str(tmp_path / "resume-test.db")
    launchpad.app.config.update(TESTING=True)
    launchpad.create_table()
    with launchpad.app.test_client() as test_client:
        yield test_client


def csrf_token(client):
    response = client.get("/login")
    assert response.status_code == 200
    with client.session_transaction() as session:
        return session["_csrf_token"]


def create_user(client):
    token = csrf_token(client)
    response = client.post(
        "/register",
        data={
            "csrf_token": token,
            "full_name": "Resume Tester",
            "email": "resume@example.com",
            "password": "test-password-123",
            "confirm_password": "test-password-123",
        },
    )
    assert response.status_code == 302
    # Registration establishes the authenticated session; render the dashboard
    # to issue a fresh CSRF token for subsequent authenticated POST requests.
    dashboard = client.get("/")
    assert dashboard.status_code == 200
    with client.session_transaction() as session:
        return session["_csrf_token"]


def test_resume_bytes_persist_and_replacement_works(client):
    token = create_user(client)

    first_bytes = b"%PDF-1.4 first resume"
    first = client.post(
        "/upload_resume",
        data={
            "csrf_token": token,
            "resume_file": (BytesIO(first_bytes), "first.pdf"),
        },
        content_type="multipart/form-data",
    )
    assert first.status_code == 302

    downloaded = client.get("/download_uploaded_resume")
    assert downloaded.status_code == 200
    assert downloaded.data == first_bytes
    assert "first.pdf" in downloaded.headers["Content-Disposition"]

    replacement_bytes = b"PK\\x03\\x04 replacement docx"
    replacement = client.post(
        "/upload_resume",
        data={
            "csrf_token": token,
            "resume_file": (BytesIO(replacement_bytes), "replacement.docx"),
        },
        content_type="multipart/form-data",
    )
    assert replacement.status_code == 302

    downloaded = client.get("/download_uploaded_resume")
    assert downloaded.status_code == 200
    assert downloaded.data == replacement_bytes
    assert "replacement.docx" in downloaded.headers["Content-Disposition"]

    conn = launchpad.get_db()
    try:
        count = conn.execute(
            "SELECT COUNT(*) AS total FROM uploaded_resumes WHERE user_id = ?",
            (1,),
        ).fetchone()["total"]
        assert count == 1
    finally:
        conn.close()


def test_empty_resume_is_rejected(client):
    token = create_user(client)
    response = client.post(
        "/upload_resume",
        data={
            "csrf_token": token,
            "resume_file": (BytesIO(b""), "empty.pdf"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert response.status_code == 200

    conn = launchpad.get_db()
    try:
        count = conn.execute(
            "SELECT COUNT(*) AS total FROM uploaded_resumes WHERE user_id = ?",
            (1,),
        ).fetchone()["total"]
        assert count == 0
    finally:
        conn.close()
