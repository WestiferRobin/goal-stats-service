"""Readiness policy, independent of Flask HTTP response construction."""

from typing import Literal

from infra.resources.db import Database, is_ready


def readiness(database: Database) -> Literal["Healthy", "Unhealthy"]:
    if not is_ready(database):
        return "Unhealthy"

    return "Healthy"
