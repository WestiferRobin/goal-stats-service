"""Shared authentication field constraints."""

import re
from typing import Annotated

from pydantic import AfterValidator, Field, SecretStr


def normalize_email(value: str) -> str:
    """Normalize and validate an email address."""
    email = value.strip().lower()

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise ValueError("Enter a valid email address.")

    return email


Email = Annotated[
    str,
    Field(strict=True, min_length=3, max_length=254),
    AfterValidator(normalize_email),
]


RegistrationPassword = Annotated[
    SecretStr,
    Field(min_length=15, max_length=128),
]


LoginPassword = Annotated[
    SecretStr,
    Field(min_length=1, max_length=128),
]
