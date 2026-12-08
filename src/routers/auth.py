"""Authentication endpoints for user accounts and sessions."""

from flask import Flask, Response, g, jsonify, request
from flask_openapi3.blueprint import APIBlueprint
from flask_openapi3.models.tag import Tag
from werkzeug.exceptions import Forbidden, RequestEntityTooLarge, Unauthorized

from exceptions.handlers import object_body
from routers.openapi import errors
from schemas.auth.request import LoginRequest, RegisterRequest
from schemas.auth.response import MessageResponse, UserResponse
from services.auth import SESSION_DURATION, AuthService

SESSION_COOKIE_NAME = "goalstats_session"
SESSION_COOKIE_PATH = "/api/v1"
CSRF_HEADER = "X-GoalStats-CSRF"


def create_auth_blueprint(
    service: AuthService,
    *,
    secure_cookie: bool,
) -> APIBlueprint:
    api = APIBlueprint(
        "auth",
        __name__,
        url_prefix="/api/v1/auth",
        abp_tags=[Tag(name="auth")],
        abp_responses={
            **errors(),
            "401": errors()["default"],
            "409": errors()["default"],
            "403": errors()["default"],
            "429": errors()["default"],
        },
    )

    @api.before_request
    def validate_body() -> None:
        if request.endpoint in {"auth.register", "auth.login"}:
            if request.content_length is None or request.content_length > 16384:
                raise RequestEntityTooLarge()
            body = request.get_json(silent=True)
            email = body.get("email", "") if isinstance(body, dict) else ""
            service.check_attempt(
                request.endpoint or "auth",
                request.remote_addr or "unknown",
                email if isinstance(email, str) else "",
            )
            object_body()

    @api.after_request
    def prevent_caching(response: Response) -> Response:
        response.headers["Cache-Control"] = "no-store"
        return response

    @api.post("/register", responses={201: UserResponse})
    def register(body: RegisterRequest) -> Response:
        """Register a new user account."""
        response = jsonify(service.register(body))
        response.status_code = 201
        return response

    @api.post("/login", responses={200: UserResponse})
    def login(body: LoginRequest) -> Response:
        """Authenticate a user and create a session."""
        user, token = service.login(
            body, previous_token=request.cookies.get(SESSION_COOKIE_NAME, "")
        )

        response = jsonify(user)

        response.set_cookie(
            SESSION_COOKIE_NAME,
            token,
            max_age=int(SESSION_DURATION.total_seconds()),
            httponly=True,
            secure=secure_cookie,
            samesite="Lax",
            path=SESSION_COOKIE_PATH,
        )
        # Retire Nikita's original narrow-path cookie so it cannot shadow the new one.
        response.delete_cookie(
            SESSION_COOKIE_NAME,
            path="/api/v1/auth",
            httponly=True,
            secure=secure_cookie,
            samesite="Lax",
        )

        return response

    @api.get("/me", responses={200: UserResponse})
    def current_user() -> Response:
        """Retrieve the currently authenticated user."""
        token = request.cookies.get(SESSION_COOKIE_NAME, "")

        return jsonify(service.get_current_user(token))

    @api.post("/logout", responses={200: MessageResponse})
    def logout() -> Response:
        """Invalidate the current authentication session."""
        token = request.cookies.get(SESSION_COOKIE_NAME, "")

        service.logout(token)

        response = jsonify({"message": "Logged out successfully."})

        response.delete_cookie(
            SESSION_COOKIE_NAME,
            path=SESSION_COOKIE_PATH,
            httponly=True,
            secure=secure_cookie,
            samesite="Lax",
        )
        response.delete_cookie(
            SESSION_COOKIE_NAME,
            path="/api/v1/auth",
            httponly=True,
            secure=secure_cookie,
            samesite="Lax",
        )

        return response

    return api


def current_user_id() -> int:
    """Only the verified session can supply the actor; never accept client owner IDs."""
    identity = getattr(g, "goalstats_user_id", None)
    if not isinstance(identity, int):
        raise Unauthorized()
    return identity


def install_authentication(app: Flask, service: AuthService) -> None:
    """Protect feature interactions and browser mutations without enabling cross-origin access.

    A required custom header makes cross-origin requests preflight; this API grants
    no CORS permissions. Origin/Fetch Metadata add independent browser checks.
    A service token authenticates the gateway, never an end-user or record owner.
    """

    def protected_endpoint() -> bool:
        if request.blueprint not in {
            "team",
            "match",
            "competition",
            "evaluation",
            "scenarios",
            "saved_predictions",
        }:
            return False
        if request.endpoint in {"team.catalog_teams", "competition.catalog_competitions"}:
            return bool(request.args)
        if request.endpoint == "match.catalog_matches":
            # Only the unchanged initial catalog page is a public preview.
            defaults = {"limit": "50", "offset": "0"}
            return any(
                key not in defaults or values != [defaults[key]]
                for key, values in request.args.lists()
            )
        return True

    @app.before_request
    def authenticate_request() -> None:
        protected = protected_endpoint()
        if protected and request.method != "OPTIONS":
            user = service.get_current_user(request.cookies.get(SESSION_COOKIE_NAME, ""))
            g.goalstats_user_id = user["user_id"]
        if (protected or request.blueprint == "auth") and request.method not in {
            "GET",
            "HEAD",
            "OPTIONS",
        }:
            if request.headers.get(CSRF_HEADER) != "1":
                raise Forbidden()
            if request.headers.get("Sec-Fetch-Site") == "cross-site":
                raise Forbidden()
            origin = request.headers.get("Origin")
            if origin is not None and origin != request.host_url.rstrip("/"):
                raise Forbidden()

    @app.after_request
    def private_response(response: Response) -> Response:
        if protected_endpoint() or request.blueprint == "auth":
            response.headers["Cache-Control"] = "no-store"
            response.vary.add("Cookie")
        return response
