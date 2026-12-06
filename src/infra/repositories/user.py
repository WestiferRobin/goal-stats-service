"""User account and authentication session persistence."""

from contextlib import AbstractContextManager
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from infra.resources.db import Database
from models.user import User
from models.user_session import UserSession


class UserRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    def transaction(self) -> AbstractContextManager[Session]:
        """Provide a transaction controlled by the calling service."""
        return self.database.transaction()

    def add(self, session: Session, user: User) -> None:
        """Create a new user account."""
        session.add(user)
        session.flush()

    def get_by_id(self, session: Session, user_id: int) -> User | None:
        """Find a user by their ID."""
        statement = select(User).where(User.user_id == user_id)
        return session.scalar(statement)

    def get_by_email(self, session: Session, email: str) -> User | None:
        """Find a user by their normalized email."""
        statement = select(User).where(User.email == email.strip().lower())
        return session.scalar(statement)

    def add_session(self, session: Session, user_session: UserSession) -> None:
        """Store a new authentication session."""
        session.add(user_session)
        session.flush()

    def get_active_session(
        self,
        session: Session,
        token_hash: str,
        now: datetime,
    ) -> UserSession | None:
        """Find a valid, unexpired authentication session."""
        statement = select(UserSession).where(
            UserSession.token_hash == token_hash,
            UserSession.expires_at > now,
        )
        return session.scalar(statement)

    def delete_session(self, session: Session, token_hash: str) -> None:
        """Invalidate an authentication session."""
        statement = (
            select(UserSession).where(UserSession.token_hash == token_hash).with_for_update()
        )

        user_session = session.scalar(statement)

        if user_session is not None:
            session.delete(user_session)
            session.flush()
