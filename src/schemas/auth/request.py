"""Authentication request contracts."""

from schemas.auth.base import (
    Email,
    LoginPassword,
    RegistrationPassword,
)
from schemas.common import Contract


class RegisterRequest(Contract):
    """Credentials required to register a new account."""

    email: Email
    password: RegistrationPassword


class LoginRequest(Contract):
    """Credentials required to log in."""

    email: Email
    password: LoginPassword
