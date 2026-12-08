"""Unit tests for authentication service operations."""

from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest
from werkzeug.exceptions import Conflict, Unauthorized

from infra.repositories.user import UserRepository
from models.user import User
from schemas.auth.request import LoginRequest, RegisterRequest
from services.auth import (
    AuthService,
    hash_password,
    hash_session_token,
    verify_password,
)

EMAIL = "test@example.com"
PASSWORD = "GoalStatsTest123!"


@pytest.fixture
def repo():
    repository = MagicMock(spec=UserRepository)
    repository.transaction.return_value.__enter__.return_value = MagicMock()
    repository.get_by_email.return_value = None
    return repository


@pytest.fixture
def service(repo):
    return AuthService(repo=repo)


@pytest.fixture
def user():
    return User(
        user_id=1,
        email=EMAIL,
        password_hash=hash_password(PASSWORD),
        created_at=datetime.now(UTC),
    )


def test_register_user(service, repo):
    def add_user(session, new_user):
        new_user.user_id = 1
        new_user.created_at = datetime.now(UTC)

    repo.add.side_effect = add_user

    body = RegisterRequest(
        email=EMAIL,
        password=PASSWORD,
    )

    result = service.register(body)

    assert result["user_id"] == 1
    assert result["email"] == EMAIL
    assert "password" not in result
    assert "password_hash" not in result

    saved_user = repo.add.call_args.args[1]

    assert saved_user.password_hash != PASSWORD
    assert verify_password(saved_user.password_hash, PASSWORD)


def test_register_duplicate_email(service, repo, user):
    repo.get_by_email.return_value = user

    body = RegisterRequest(
        email=EMAIL,
        password=PASSWORD,
    )

    with pytest.raises(Conflict):
        service.register(body)

    repo.add.assert_not_called()


def test_login_success(service, repo, user):
    repo.get_by_email.return_value = user

    body = LoginRequest(
        email=EMAIL,
        password=PASSWORD,
    )

    result, token = service.login(body)

    assert result["email"] == EMAIL
    assert "password_hash" not in result
    assert token

    saved_session = repo.add_session.call_args.args[1]

    assert saved_session.user_id == user.user_id
    assert saved_session.token_hash == hash_session_token(token)
    assert saved_session.token_hash != token
    assert saved_session.expires_at > datetime.now(UTC)


def test_login_wrong_password(service, repo, user):
    repo.get_by_email.return_value = user

    body = LoginRequest(
        email=EMAIL,
        password="WrongPassword",
    )

    with pytest.raises(Unauthorized):
        service.login(body)

    repo.add_session.assert_not_called()


def test_login_unknown_email(service, repo):
    body = LoginRequest(
        email="unknown@example.com",
        password=PASSWORD,
    )

    with pytest.raises(Unauthorized):
        service.login(body)

    repo.add_session.assert_not_called()


def test_get_current_user(service, repo, user):
    active_session = MagicMock()
    active_session.user_id = user.user_id

    repo.get_active_session.return_value = active_session
    repo.get_by_id.return_value = user

    result = service.get_current_user("test-token")

    assert result["user_id"] == user.user_id
    assert result["email"] == EMAIL


def test_get_current_user_invalid_session(service, repo):
    repo.get_active_session.return_value = None

    with pytest.raises(Unauthorized):
        service.get_current_user("invalid-token")


def test_get_current_user_missing_token(service, repo):
    with pytest.raises(Unauthorized):
        service.get_current_user("")

    repo.get_active_session.assert_not_called()


def test_logout(service, repo):
    service.logout("test-token")

    repo.delete_session.assert_called_once()

    stored_hash = repo.delete_session.call_args.args[1]

    assert stored_hash == hash_session_token("test-token")


def test_logout_without_token(service, repo):
    service.logout("")

    repo.delete_session.assert_not_called()
