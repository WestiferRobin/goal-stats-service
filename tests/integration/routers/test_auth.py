"""Real PostgreSQL authentication, browser protections and saved-record isolation."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select, text
from werkzeug.exceptions import TooManyRequests

from infra.repositories.user import UserRepository
from models.user import User
from models.user_session import UserSession
from services.auth import AuthService, hash_session_token, verify_password
from tests.fixtures.historical_database import snapshot

pytestmark = pytest.mark.postgres
PASSWORD = "A sufficiently long password!"
CSRF = {"X-GoalStats-CSRF": "1"}
AUTH = "/api/v1/auth"
SAVED = "/api/v1/scenarios"


def account(app, email):
    client = app.test_client()
    client.environ_base["HTTP_X_GOALSTATS_CSRF"] = "1"
    body = {"email": email, "password": PASSWORD}
    response = client.post(AUTH + "/register", json=body)
    assert response.status_code == 201, response.json
    assert client.post(AUTH + "/login", json=body).status_code == 200
    return client, response.json


@pytest.mark.parametrize("size,status", [(14, 400), (15, 201), (128, 201), (129, 400)])
def test_registration_limits_and_hashes(scenario_client, import_database, size, status):
    client = scenario_client.application.test_client()
    response = client.post(
        AUTH + "/register",
        headers=CSRF,
        json={"email": "  NEW@Example.COM  ", "password": "z" * size},
    )
    assert response.status_code == status
    with import_database.transaction() as session:
        user = session.scalar(select(User).where(User.email == "new@example.com"))
        if status == 201:
            assert set(response.json) == {"user_id", "email", "created_at"}
            assert user.password_hash.startswith("scrypt:32768:8:1$")
            assert verify_password(user.password_hash, "z" * size)
            assert (
                client.post(
                    AUTH + "/register",
                    headers=CSRF,
                    json={"email": "new@example.com", "password": "z" * size},
                ).status_code
                == 409
            )
        else:
            assert user is None


def test_session_expiry_rotation_logout_and_cookie(scenario_client, import_database):
    client, user = account(scenario_client.application, "new@example.com")
    token = client.get_cookie("goalstats_session", path="/api/v1").value
    with import_database.transaction() as session:
        stored = session.scalar(select(UserSession).where(UserSession.user_id == user["user_id"]))
        assert stored.token_hash == hash_session_token(token) and stored.token_hash != token
        assert (
            timedelta(hours=23, minutes=59)
            < stored.expires_at - datetime.now(UTC)
            <= timedelta(hours=24)
        )
    client.set_cookie("goalstats_session", token, path="/api/v1/auth")
    response = client.post(AUTH + "/login", json={"email": user["email"], "password": PASSWORD})
    assert client.get_cookie("goalstats_session", path="/api/v1/auth") is None
    cookie = response.headers["Set-Cookie"]
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie and "Path=/api/v1" in cookie
    assert "Max-Age=86400" in cookie and "Secure" not in cookie and "Domain=" not in cookie
    assert response.headers["Cache-Control"] == "no-store"
    replacement = client.get_cookie("goalstats_session", path="/api/v1").value
    assert replacement != token
    other = scenario_client.application.test_client()
    other.set_cookie("goalstats_session", token, path="/api/v1")
    assert other.get(AUTH + "/me").status_code == 401
    assert client.get(AUTH + "/me").json == user
    with import_database.transaction() as session:
        session.execute(
            text(
                "UPDATE user_sessions SET expires_at=now() - interval '1 second' WHERE user_id=:id"
            ),
            {"id": user["user_id"]},
        )
    assert client.get(AUTH + "/me").status_code == 401
    assert client.get(SAVED).status_code == 401
    assert (
        client.post(
            AUTH + "/login", json={"email": user["email"], "password": PASSWORD}
        ).status_code
        == 200
    )
    response = client.post(AUTH + "/logout")
    assert response.status_code == 200 and "Max-Age=0" in response.headers["Set-Cookie"]
    assert client.get(AUTH + "/me").status_code == 401
    assert client.post(AUTH + "/logout").status_code == 200
    with import_database.transaction() as session:
        assert (
            session.scalar(select(UserSession).where(UserSession.user_id == user["user_id"]))
            is None
        )


@pytest.mark.parametrize(
    "method,path",
    [
        ("get", SAVED),
        ("post", SAVED),
        ("get", SAVED + "/1"),
        ("patch", SAVED + "/1"),
        ("post", SAVED + "/1/predictions"),
        ("get", SAVED + "/1/predictions"),
        ("get", "/api/v1/predictions/1"),
    ],
)
def test_guests_cannot_access_saved_records(scenario_client, method, path):
    guest = scenario_client.application.test_client()
    response = getattr(guest, method)(path, headers=CSRF)
    assert response.status_code == 401
    assert response.mimetype == "application/problem+json"
    assert response.headers["Cache-Control"] == "no-store"


def test_user_isolation_and_legacy_records(scenario_client, scenario_body, import_database):
    app = scenario_client.application
    a, ua = account(app, "a@example.com")
    b, ub = account(app, "b@example.com")
    sa = a.post(SAVED, json=scenario_body)
    sb = b.post(SAVED, json=scenario_body)
    assert sa.status_code == sb.status_code == 201
    pa = a.post(sa.headers["Location"] + "/predictions")
    assert pa.status_code == 201
    for client, own, other in ((a, sa, sb), (b, sb, sa)):
        assert client.get(SAVED).json == [own.json]
        assert client.get(own.headers["Location"]).status_code == 200
        assert client.get(other.headers["Location"]).status_code == 404
        assert client.patch(other.headers["Location"], json={"match_minute": 70}).status_code == 404
        assert client.post(other.headers["Location"] + "/predictions").status_code == 404
        assert client.get(other.headers["Location"] + "/predictions").status_code == 404
        assert (
            client.post(SAVED, json={**scenario_body, "owner_user_id": ub["user_id"]}).status_code
            == 400
        )
    assert b.get(pa.headers["Location"]).status_code == 404
    assert a.get(pa.headers["Location"]).json == pa.json
    with import_database.engine.begin() as connection:
        assert (
            connection.scalar(
                text("SELECT owner_user_id FROM scenarios WHERE scenario_id=:id"),
                {"id": sa.json["scenario_id"]},
            )
            == ua["user_id"]
        )
        # Simulate a retained legacy record without altering its saved payload.
        connection.execute(
            text("UPDATE scenarios SET owner_user_id=NULL WHERE scenario_id=:id"),
            {"id": sa.json["scenario_id"]},
        )
    before = snapshot(import_database)
    for client in (a, b):
        assert client.get(sa.headers["Location"]).status_code == 404
        assert client.patch(sa.headers["Location"], json={"match_minute": 70}).status_code == 404
        assert client.post(sa.headers["Location"] + "/predictions").status_code == 404
        assert client.get(sa.headers["Location"] + "/predictions").status_code == 404
        assert client.get(pa.headers["Location"]).status_code == 404
    assert a.get(SAVED).json == []
    assert snapshot(import_database) == before
    assert app.test_client().get("/api/v1/catalog/teams").status_code == 200


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"X-GoalStats-CSRF": "wrong"},
        {**CSRF, "Origin": "https://evil.example"},
        {**CSRF, "Origin": "null"},
        {**CSRF, "Sec-Fetch-Site": "cross-site"},
    ],
)
@pytest.mark.parametrize("path", ["/register", "/login", "/logout"])
def test_csrf_rejection_precedes_credential_work(scenario_client, import_database, headers, path):
    before = snapshot(import_database)
    response = scenario_client.application.test_client().post(
        AUTH + path, headers=headers, json={"email": "evil@example.com", "password": PASSWORD}
    )
    assert response.status_code == 403
    assert "Access-Control-Allow-Origin" not in response.headers
    assert snapshot(import_database) == before


def test_saved_mutations_require_csrf(scenario_client, scenario_body, import_database):
    saved = scenario_client.post(SAVED, json=scenario_body)
    before = snapshot(import_database)
    for method, path, data in (
        ("post", SAVED, scenario_body),
        ("patch", saved.headers["Location"], {"match_minute": 70}),
        ("post", saved.headers["Location"] + "/predictions", None),
    ):
        response = getattr(scenario_client, method)(
            path, headers={"X-GoalStats-CSRF": ""}, json=data
        )
        assert response.status_code == 403
    assert snapshot(import_database) == before


def test_throttle_shared_across_workers_and_atomic(scenario_client, import_database):
    def attempt(_):
        service = AuthService(repo=UserRepository(import_database))
        try:
            service.check_attempt("auth.login", "192.0.2.1", "same@example.com")
            return True
        except TooManyRequests:
            return False

    with ThreadPoolExecutor(max_workers=4) as workers:
        assert sum(workers.map(attempt, range(12))) == 10
    with pytest.raises(TooManyRequests):
        AuthService(repo=UserRepository(import_database)).check_attempt(
            "auth.login", "192.0.2.2", " SAME@example.com "
        )
    with import_database.engine.connect() as connection:
        assert connection.scalar(text("SELECT max(attempts) FROM auth_attempts")) == 13
        assert (
            connection.scalar(text("SELECT count(*) FROM auth_attempts WHERE bucket LIKE '%@%'"))
            == 0
        )


def test_http_throttle_and_uniform_login_failure(scenario_client):
    client = scenario_client.application.test_client()
    responses = [
        client.post(
            AUTH + "/login",
            headers=CSRF,
            json={"email": "absent@example.com", "password": PASSWORD},
        )
        for _ in range(11)
    ]
    assert [r.status_code for r in responses] == [401] * 10 + [429]
    assert int(responses[-1].headers["Retry-After"]) > 0
    user, _ = account(scenario_client.application, "real@example.com")
    wrong = user.post(AUTH + "/login", json={"email": "real@example.com", "password": "wrong"})
    assert wrong.json == responses[0].json
    assert "password" not in str(wrong.json)


def test_production_gateway_token_is_not_user_identity(
    scenario_client, postgres_config, app_factory, scenario_body
):
    token = "test-gateway-token-" + "x" * 32
    app = app_factory({**postgres_config, "APP_ENV": "production", "SERVICE_API_TOKEN": token})
    client = app.test_client()
    credentials = {"email": "prod@example.com", "password": PASSWORD}
    headers = {**CSRF, "Authorization": "Bearer " + token}
    assert client.post(AUTH + "/register", headers=CSRF, json=credentials).status_code == 401
    assert client.post(AUTH + "/register", headers=headers, json=credentials).status_code == 201
    response = client.post(AUTH + "/login", headers=headers, json=credentials)
    assert response.status_code == 200 and "Secure" in response.headers["Set-Cookie"]
    assert client.get(AUTH + "/me").status_code == 200
    assert client.post(SAVED, headers=CSRF, json=scenario_body).status_code == 401
    assert client.post(SAVED, headers=headers, json=scenario_body).status_code == 201
    assert app.test_client().post(SAVED, headers=headers, json=scenario_body).status_code == 401


def test_body_size_and_preflight(scenario_client):
    client = scenario_client.application.test_client()
    assert (
        client.post(AUTH + "/login", headers=CSRF, json={"email": "x" * 17000}).status_code == 413
    )
    response = client.options(
        AUTH + "/login",
        headers={
            "Origin": "https://evil.example",
            "Access-Control-Request-Headers": "X-GoalStats-CSRF",
        },
    )
    assert "Access-Control-Allow-Origin" not in response.headers


def test_ip_throttle_window_and_cleanup(scenario_client, import_database, monkeypatch):
    service = AuthService(repo=UserRepository(import_database))
    # Exercise the IP limit independently of the account limit.
    for i in range(100):
        service.check_attempt("auth.register", "192.0.2.10", f"user{i}@example.com")
    with pytest.raises(TooManyRequests):
        service.check_attempt("auth.register", "192.0.2.10", "next@example.com")
    with import_database.engine.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM auth_attempts")) == 101
    clock = datetime.now(UTC) + timedelta(days=2)

    class Future:
        @staticmethod
        def now(_):
            return clock

    monkeypatch.setattr("services.auth.datetime", Future)
    service.check_attempt("auth.register", "192.0.2.10", "next@example.com")
    with import_database.engine.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM auth_attempts")) == 2


def test_database_unavailable_does_not_authenticate(app_factory, explicit_config):
    app = app_factory(explicit_config)
    client = app.test_client()
    client.set_cookie("goalstats_session", "untrusted", path="/api/v1")
    assert client.get(SAVED).status_code == 500
    assert (
        client.post(
            AUTH + "/login", headers=CSRF, json={"email": "a@example.com", "password": PASSWORD}
        ).status_code
        == 500
    )
