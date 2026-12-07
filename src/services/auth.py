"""Authentication service and password security helpers."""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy.exc import IntegrityError
from werkzeug.exceptions import Conflict, TooManyRequests, Unauthorized
from werkzeug.security import check_password_hash, generate_password_hash

from infra.repositories.user import UserRepository
from infra.resources.db import Database
from models.user import User
from models.user_session import UserSession
from schemas.auth.request import LoginRequest, RegisterRequest
from schemas.auth.response import UserResponse

SESSION_DURATION = timedelta(hours=24)


def hash_password(password: str) -> str:
    """Generate a secure hash for a user's password."""
    return generate_password_hash(password, method="scrypt:32768:8:1")


def verify_password(password_hash: str, password: str) -> bool:
    """Verify a password against its stored hash."""
    return check_password_hash(password_hash, password)


def generate_session_token() -> str:
    """Generate a secure random session token."""
    return secrets.token_urlsafe(32)


def hash_session_token(token: str) -> str:
    """Hash a session token before storing it."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class AuthService:
    def __init__(self, *, repo: UserRepository) -> None:
        self.repo = repo
        self._dummy_password_hash = hash_password(secrets.token_urlsafe(32))

    @property
    def database(self) -> Database:
        """Return the shared application database."""
        return self.repo.database

    @staticmethod
    def _response(user: User) -> dict[str, Any]:
        """Return public account information only."""
        if user.email is None or user.password_hash is None:
            raise Unauthorized("Authentication required.")

        return UserResponse(
            user_id=user.user_id,
            email=user.email,
            created_at=user.created_at,
        ).model_dump(mode="json")

    def register(self, body: RegisterRequest) -> dict[str, Any]:
        """Register a new user account."""
        password_hash = hash_password(body.password.get_secret_value())

        try:
            with self.repo.transaction() as session:
                existing = self.repo.get_by_email(session, body.email)

                if existing is not None:
                    raise Conflict("Email is already registered.")

                user = User(
                    email=body.email,
                    password_hash=password_hash,
                )

                self.repo.add(session, user)
                result = self._response(user)

            return result

        except IntegrityError as error:
            if getattr(error.orig, "sqlstate", None) == "23505":
                raise Conflict("Email is already registered.") from None
            raise

    def login(self, body: LoginRequest, *, previous_token: str = "") -> tuple[dict[str, Any], str]:
        """Verify credentials and create a session."""
        with self.repo.transaction() as session:
            user = self.repo.get_by_email(session, body.email)

            password_hash = (
                user.password_hash
                if user is not None and user.password_hash is not None
                else self._dummy_password_hash
            )

            valid_password = verify_password(
                password_hash,
                body.password.get_secret_value(),
            )

            if user is None or user.password_hash is None or not valid_password:
                raise Unauthorized("Invalid email or password.")

            token = generate_session_token()

            user_session = UserSession(
                user_id=user.user_id,
                token_hash=hash_session_token(token),
                expires_at=datetime.now(UTC) + SESSION_DURATION,
            )

            if previous_token:
                self.repo.delete_session(session, hash_session_token(previous_token))
            self.repo.add_session(session, user_session)
            result = self._response(user)

        return result, token

    def get_current_user(self, token: str) -> dict[str, Any]:
        """Return the user associated with a valid session."""
        if not token:
            raise Unauthorized("Authentication required.")

        with self.repo.transaction() as session:
            user_session = self.repo.get_active_session(
                session,
                hash_session_token(token),
                datetime.now(UTC),
            )

            if user_session is None:
                raise Unauthorized("Invalid or expired session.")

            user = self.repo.get_by_id(session, user_session.user_id)

            if user is None:
                raise Unauthorized("Authentication required.")

            return self._response(user)

    def logout(self, token: str) -> None:
        """Invalidate the current authentication session."""
        if not token:
            return

        with self.repo.transaction() as session:
            self.repo.delete_session(
                session,
                hash_session_token(token),
            )

    def check_attempt(self, operation: str, address: str, email: str) -> None:
        """Limit each endpoint to 100 attempts/IP and 10/account per 15 minutes.

        Includes successful and failed requests. Never trust forwarded IP headers.
        Counters commit before credential validation, including on rejection.
        """
        now = datetime.now(UTC)
        window = now.replace(minute=now.minute // 15 * 15, second=0, microsecond=0)
        limits = [("ip:" + address, 100), ("account:" + email.strip().lower(), 10)]
        denied = False
        with self.repo.transaction() as session:
            self.repo.expire_attempts(session, now - timedelta(days=1))
            for identifier, limit in limits:
                bucket = hashlib.sha256((operation + ":" + identifier).encode()).hexdigest()
                if self.repo.consume_attempt(session, bucket, window) > limit:
                    denied = True
                    break
        if denied:
            retry = max(1, int((window + timedelta(minutes=15) - now).total_seconds()) + 1)
            raise TooManyRequests(retry_after=retry)
