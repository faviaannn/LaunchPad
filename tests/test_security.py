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


def test_profile_and_skill_forms_require_and_accept_csrf(client):
    register_user(client)
    token = get_csrf_token(client, "/")

    profile_response = client.post(
        "/save_profile",
        data={
            "csrf_token": token,
            "full_name": "Updated Student",
            "college": "Example College",
            "course": "BSc IT",
            "graduation_year": "2027",
            "career_goal": "Software Developer",
        },
    )
    assert profile_response.status_code == 302

    connection = launchpad.get_db()
    try:
        profile = connection.execute(
            "SELECT full_name, college FROM student_profiles WHERE user_id = ?",
            (1,),
        ).fetchone()
        assert profile["full_name"] == "Updated Student"
        assert profile["college"] == "Example College"
    finally:
        connection.close()

    assert client.post(
        "/add_skill",
        data={"name": "Python", "level": "Intermediate"},
    ).status_code == 400

    assert client.post(
        "/add_skill",
        data={
            "csrf_token": token,
            "name": "Python",
            "level": "Intermediate",
        },
    ).status_code == 302

    connection = launchpad.get_db()
    try:
        skill = connection.execute(
            "SELECT id FROM skills WHERE user_id = ? AND name = ?",
            (1, "Python"),
        ).fetchone()
        assert skill is not None
        skill_id = skill["id"]
    finally:
        connection.close()

    assert client.post(
        f"/delete_skill/{skill_id}",
        data={"csrf_token": token},
    ).status_code == 302


def test_resume_upload_download_and_pdf_generation_are_csrf_protected(client):
    from io import BytesIO

    register_user(client)
    token = get_csrf_token(client, "/resume")

    rejected_upload = client.post(
        "/upload_resume",
        data={"resume_file": (BytesIO(b"%PDF-1.4 test"), "test.pdf")},
        content_type="multipart/form-data",
    )
    assert rejected_upload.status_code == 400

    uploaded = client.post(
        "/upload_resume",
        data={
            "csrf_token": token,
            "resume_file": (BytesIO(b"%PDF-1.4 test"), "test.pdf"),
        },
        content_type="multipart/form-data",
    )
    assert uploaded.status_code == 302

    download = client.get("/download_uploaded_resume")
    assert download.status_code == 200
    assert download.data == b"%PDF-1.4 test"

    generated = client.post(
        "/generate_resume",
        data={
            "csrf_token": token,
            "full_name": "Test Student",
            "email": "student@example.com",
        },
    )
    assert generated.status_code == 200
    assert generated.mimetype == "application/pdf"
    assert generated.data.startswith(b"%PDF")


def test_interview_performance_summary_persists_after_dashboard_reload(client):
    register_user(client)
    token = get_csrf_token(client, "/")

    for score in (80, 60):
        response = client.post(
            "/save_score",
            json={"score": score},
            headers={"X-CSRFToken": token},
        )
        assert response.status_code == 200

    dashboard = client.get("/")
    assert dashboard.status_code == 200
    assert b'<strong id="answers-count">2</strong>' in dashboard.data
    assert b'<strong id="average-score">70%</strong>' in dashboard.data
    assert b'data-total-score="140"' in dashboard.data
    assert b'style="width: 70%;"' in dashboard.data


def test_legacy_render_host_redirects_to_primary_service(client, monkeypatch):
    monkeypatch.setenv(
        "CANONICAL_URL",
        "https://launchpad-1-6359.onrender.com",
    )

    response = client.get(
        "/login?next=%2Fdashboard",
        base_url="https://launchpad-r8kt.onrender.com",
    )

    assert response.status_code == 308
    assert response.headers["Location"] == (
        "https://launchpad-1-6359.onrender.com/login?next=%2Fdashboard"
    )


def test_primary_render_host_does_not_redirect(client, monkeypatch):
    monkeypatch.setenv(
        "CANONICAL_URL",
        "https://launchpad-1-6359.onrender.com",
    )

    response = client.get(
        "/login",
        base_url="https://launchpad-1-6359.onrender.com",
    )

    assert response.status_code == 200
