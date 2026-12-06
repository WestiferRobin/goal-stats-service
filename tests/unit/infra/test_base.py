"""Readiness policy without HTTP or real providers."""

from unittest.mock import Mock

import pytest

from infra import base


@pytest.mark.parametrize(
    ("database_ready", "expected"),
    [
        (True, "Healthy"),
        (False, "Unhealthy"),
    ],
)
def test_database_readiness(monkeypatch, database_ready, expected):
    database = object()
    probe = Mock(return_value=database_ready)

    monkeypatch.setattr(base, "is_ready", probe)

    assert base.readiness(database) == expected
    probe.assert_called_once_with(database)


def test_unexpected_database_probe_errors_propagate(monkeypatch):
    probe = Mock()
    failure = RuntimeError("probe failure")
    probe.side_effect = failure

    monkeypatch.setattr(base, "is_ready", probe)

    with pytest.raises(RuntimeError) as caught:
        base.readiness(object())

    assert caught.value is failure
