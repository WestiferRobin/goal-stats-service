"""Approved ten-view guest preview policy, enforced without a frontend."""

import pytest
from sqlalchemy import text

from tests.fixtures.historical_database import snapshot

pytestmark = pytest.mark.postgres
PROTECTED = [
    ("get", "/api/v1/catalog/teams/1"),
    ("get", "/api/v1/catalog/teams/1/summary"),
    ("get", "/api/v1/catalog/matches/1"),
    ("get", "/api/v1/catalog/matches/insights?team1_id=1&team2_id=2"),
    ("get", "/api/v1/catalog/matches?team_id=1"),
    ("get", "/api/v1/catalog/matches?offset=50"),
    ("get", "/api/v1/catalog/matches?limit=200"),
    ("get", "/api/v1/catalog/matches?limit=50&limit=50"),
    ("post", "/api/v1/predictions/preview"),
    ("post", "/api/v1/competitions/simulate"),
    ("post", "/api/v1/evaluations/backtests"),
    ("get", "/api/v1/scenarios"),
    ("post", "/api/v1/scenarios"),
]


@pytest.mark.parametrize("method,path", PROTECTED)
def test_guest_direct_requests_cannot_bypass_ui(scenario_client, import_database, method, path):
    guest = scenario_client.application.test_client()
    before = snapshot(import_database)
    response = guest.open(
        path,
        method=method.upper(),
        headers={"X-GoalStats-CSRF": "1"},
        **({"json": {}} if method == "post" else {}),
    )
    assert response.status_code == 401
    assert response.mimetype == "application/problem+json"
    assert response.headers["Cache-Control"] == "no-store"
    assert snapshot(import_database) == before


@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/catalog/teams",
        "/api/v1/catalog/competitions",
        "/api/v1/catalog/matches",
        "/api/v1/catalog/matches?limit=50&offset=0",
        "/health",
        "/ready",
    ],
)
def test_initial_public_previews(scenario_client, path):
    assert scenario_client.application.test_client().get(path).status_code == 200


@pytest.mark.parametrize("expire", [False, True])
def test_full_access_then_logout_or_expiration(
    scenario_client, import_database, scenario_body, expire
):
    paths = [path for method, path in PROTECTED[:7] if method == "get"]
    for path in paths:
        assert scenario_client.get(path).status_code == 200
    body = {k: v for k, v in scenario_body.items() if k not in {"title", "match_id"}}
    assert scenario_client.post("/api/v1/predictions/preview", json=body).status_code == 200
    if expire:
        with import_database.engine.begin() as connection:
            connection.execute(
                text("UPDATE user_sessions SET expires_at=now() - interval '1 second'")
            )
    else:
        assert scenario_client.post("/api/v1/auth/logout").status_code == 200
    for method, path in PROTECTED:
        assert scenario_client.open(path, method=method.upper()).status_code == 401
    assert scenario_client.get("/api/v1/catalog/teams").status_code == 200


def test_service_token_does_not_grant_feature_access(scenario_client, postgres_config, app_factory):
    token = "gateway-token-" + "x" * 40
    client = app_factory(
        {**postgres_config, "APP_ENV": "production", "SERVICE_API_TOKEN": token}
    ).test_client()
    for method, path in PROTECTED:
        response = client.open(
            path,
            method=method.upper(),
            headers={"Authorization": "Bearer " + token, "X-GoalStats-CSRF": "1"},
        )
        assert response.status_code == 401
