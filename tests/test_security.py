import pytest

import app as launchpad


@pytest.fixture
def client(tmp_path, monkeypatch):
    # Keep automated tests isolated from any configured production database.
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("RENDER", raising=False)
    launchpad.DB_NAME = str(tmp_path / "launchpad-test.db")
    launchpad.app.config.update(TESTING=True)

    launchpad.create_table()

    with launchpad.app.test_client() as test_client:
        yield test_client


def get_csrf_token(client, page="/login"):
    response = client.get(page)
    assert response.status_code == 200

    with client.session_transaction() as session:
        return session["_csrf_token"]


def register_user(client):
    token = get_csrf_token(client, "/register")
    response = client.post(
        "/register",
        data={
            "csrf_token": token,
            "full_name": "Test Student",
            "email": "student@example.com",
            "password": "test-password-123",
            "confirm_password": "test-password-123",
        },
    )
    assert response.status_code == 302


def test_post_without_csrf_token_is_rejected(client):
    response = client.post(
        "/register",
        data={
            "full_name": "Test Student",
            "email": "student@example.com",
            "password": "test-password-123",
            "confirm_password": "test-password-123",
        },
    )

    assert response.status_code == 400
    assert b"security token" in response.data.lower()


def test_registration_and_login_forms_receive_csrf_tokens(client):
    register_token = get_csrf_token(client, "/register")
    assert register_token

    # A successful registration clears the old session; a fresh page
    # request must issue a new token for the authenticated session.
    response = client.post(
        "/register",
        data={
            "csrf_token": register_token,
            "full_name": "Test Student",
            "email": "student@example.com",
            "password": "test-password-123",
            "confirm_password": "test-password-123",
        },
    )
    assert response.status_code == 302

    with client.session_transaction() as session:
        assert session.get("user_id") is not None

    client.get("/logout", follow_redirects=False)
    with client.session_transaction() as session:
        session.clear()

    login_token = get_csrf_token(client, "/login")
    response = client.post(
        "/login",
        data={
            "csrf_token": login_token,
            "email": "student@example.com",
            "password": "test-password-123",
        },
    )
    assert response.status_code == 302

    with client.session_transaction() as session:
        assert session.get("user_id") is not None


def test_application_changes_require_csrf_token(client):
    register_user(client)
    token = get_csrf_token(client, "/")

    form_data = {
        "company": "Example Ltd",
        "role": "Graduate Developer",
        "status": "Applied",
        "applied_date": "2027-01-01",
    }

    rejected = client.post("/add", data=form_data)
    assert rejected.status_code == 400

    accepted = client.post(
        "/add",
        data={**form_data, "csrf_token": token},
    )
    assert accepted.status_code == 302

    connection = launchpad.get_db()
    try:
        row = connection.execute(
            "SELECT company FROM applications WHERE user_id = ?",
            (1,),
        ).fetchone()
        assert row is not None
        assert row["company"] == "Example Ltd"
    finally:
        connection.close()


def test_json_interview_score_requires_csrf_header(client):
    register_user(client)
    token = get_csrf_token(client, "/")

    rejected = client.post(
        "/save_score",
        json={"score": 82},
    )
    assert rejected.status_code == 400

    accepted = client.post(
        "/save_score",
        json={"score": 82},
        headers={"X-CSRFToken": token},
    )
    assert accepted.status_code == 200
    assert accepted.get_json()["message"] == "Score saved successfully"


def test_logout_is_post_only_and_csrf_protected(client):
    register_user(client)
    token = get_csrf_token(client, "/")

    assert client.get("/logout").status_code == 405
    assert client.post("/logout").status_code == 400

    response = client.post(
        "/logout",
        data={"csrf_token": token},
    )
    assert response.status_code == 302

    with client.session_transaction() as session:
        assert "user_id" not in session
