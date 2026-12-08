"""Unit tests for authentication request contracts."""

import pytest
from pydantic import ValidationError

from schemas.auth.request import LoginRequest, RegisterRequest


def test_register_normalizes_email():
    request = RegisterRequest(
        email="  TEST@Example.com  ",
        password="GoalStatsTest123!",
    )

    assert request.email == "test@example.com"


def test_register_accepts_valid_password():
    request = RegisterRequest(
        email="test@example.com",
        password="GoalStatsTest123!",
    )

    assert request.password.get_secret_value() == "GoalStatsTest123!"


def test_register_rejects_short_password():
    with pytest.raises(ValidationError):
        RegisterRequest(
            email="test@example.com",
            password="short",
        )


def test_register_rejects_invalid_email():
    with pytest.raises(ValidationError):
        RegisterRequest(
            email="invalid-email",
            password="GoalStatsTest123!",
        )


def test_register_rejects_long_password():
    with pytest.raises(ValidationError):
        RegisterRequest(
            email="test@example.com",
            password="a" * 129,
        )


def test_register_masks_password():
    request = RegisterRequest(
        email="test@example.com",
        password="GoalStatsTest123!",
    )

    assert "GoalStatsTest123!" not in repr(request)


def test_login_accepts_nonempty_password():
    request = LoginRequest(
        email="test@example.com",
        password="short",
    )

    assert request.password.get_secret_value() == "short"


def test_login_rejects_empty_password():
    with pytest.raises(ValidationError):
        LoginRequest(
            email="test@example.com",
            password="",
        )


def test_register_rejects_extra_fields():
    with pytest.raises(ValidationError):
        RegisterRequest(
            email="test@example.com",
            password="GoalStatsTest123!",
            user_id=1,
        )
