"""Authentication response contracts."""

from schemas.common import CatalogID, Contract, Timestamp


class UserResponse(Contract):
    """Public account information."""

    user_id: CatalogID
    email: str
    created_at: Timestamp


class MessageResponse(Contract):
    """Authentication operation confirmation."""

    message: str
