"""Provider-independent liveness and operational readiness."""

from flask import Response
from flask_openapi3.blueprint import APIBlueprint
from flask_openapi3.models.tag import Tag

from infra.base import readiness
from infra.resources.db import Database


def create_health_blueprint(database: Database) -> APIBlueprint:
    blueprint = APIBlueprint(
        "health",
        __name__,
        abp_tags=[Tag(name="infra", description="Liveness and readiness")],
    )

    @blueprint.get(
        "/health",
        summary="Check service liveness",
        responses={
            200: {
                "description": "Service is running",
                "content": {
                    "text/plain": {
                        "schema": {
                            "type": "string",
                            "enum": ["Healthy"],
                        }
                    }
                },
            }
        },
    )
    def health() -> Response:
        return Response("Healthy", status=200, mimetype="text/plain")

    @blueprint.get(
        "/ready",
        summary="Check database and schema readiness",
        responses={
            200: {
                "description": "Database and schema are ready",
                "content": {
                    "text/plain": {
                        "schema": {
                            "type": "string",
                            "enum": ["Healthy"],
                        }
                    }
                },
            },
            503: {
                "description": "Database or schema is unavailable",
                "content": {
                    "text/plain": {
                        "schema": {
                            "type": "string",
                            "enum": ["Unhealthy"],
                        }
                    }
                },
            },
        },
    )
    def ready() -> Response:
        result = readiness(database)
        return Response(
            result,
            status=503 if result == "Unhealthy" else 200,
            mimetype="text/plain",
        )

    return blueprint
