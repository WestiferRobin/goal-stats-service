from unittest.mock import create_autospec

import pytest
from flask import Flask

from infra.resources.db import Database
from routers.infra import create_health_blueprint


@pytest.mark.parametrize(
    ("database_ready", "body", "status"),
    [
        (True, "Healthy", 200),
        (False, "Unhealthy", 503),
    ],
)
def test_health_uses_database_only(monkeypatch, database_ready, body, status):
    database = create_autospec(Database, instance=True)
    probes = []

    def probe(actual):
        assert actual is database
        probes.append(actual)
        return database_ready

    monkeypatch.setattr("infra.base.is_ready", probe)

    app = Flask(__name__)
    app.register_blueprint(create_health_blueprint(database))

    assert app.extensions == {}

    client = app.test_client()

    response = client.get("/health")
    assert response.status_code == 200
    assert response.text == "Healthy"
    assert probes == []

    response = client.get("/ready")
    assert response.status_code == status
    assert response.text == body
    assert response.mimetype == "text/plain"
    assert probes == [database]
