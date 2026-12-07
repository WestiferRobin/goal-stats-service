"""Unit tests for authentication password helpers."""

from services.auth import (
    generate_session_token,
    hash_password,
    hash_session_token,
    verify_password,
)


def test_hash_password():
    password = "GoalStatsTest123!"
    password_hash = hash_password(password)

    assert password_hash != password


def test_verify_correct_password():
    password = "GoalStatsTest123!"
    password_hash = hash_password(password)

    assert verify_password(password_hash, password) is True


def test_verify_incorrect_password():
    password_hash = hash_password("GoalStatsTest123!")

    assert verify_password(password_hash, "WrongPassword") is False


def test_password_hashes_use_unique_salts():
    password = "GoalStatsTest123!"

    first_hash = hash_password(password)
    second_hash = hash_password(password)

    assert first_hash != second_hash


def test_generate_session_token():
    token = generate_session_token()

    assert isinstance(token, str)
    assert len(token) >= 43


def test_session_tokens_are_unique():
    first_token = generate_session_token()
    second_token = generate_session_token()

    assert first_token != second_token


def test_hash_session_token():
    token = generate_session_token()
    token_hash = hash_session_token(token)

    assert token_hash != token
    assert len(token_hash) == 64


def test_session_token_hash_is_consistent():
    token = generate_session_token()

    assert hash_session_token(token) == hash_session_token(token)


def test_different_tokens_have_different_hashes():
    first_token = generate_session_token()
    second_token = generate_session_token()

    assert hash_session_token(first_token) != hash_session_token(second_token)
