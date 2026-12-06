"""Authentication endpoints for user accounts and sessions."""

from flask import Response, jsonify, request
from flask_openapi3.blueprint import APIBlueprint
from flask_openapi3.models.tag import Tag

from exceptions.handlers import object_body
from routers.openapi import errors
from schemas.auth.request import LoginRequest, RegisterRequest
from schemas.auth.response import MessageResponse, UserResponse
from services.auth import SESSION_DURATION, AuthService

SESSION_COOKIE_NAME = "goalstats_session"
SESSION_COOKIE_PATH = "/api/v1/auth"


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
        },
    )

    @api.before_request
    def validate_body() -> None:
        if request.endpoint in {"auth.register", "auth.login"}:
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
        user, token = service.login(body)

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

        return response

    return api
