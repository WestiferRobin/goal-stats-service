"""Forward authentication migration preserves identities and rejects destructive rollback."""

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from tests.fixtures.historical_database import snapshot

pytestmark = pytest.mark.postgres


def configuration():
    return Config(str(Path(__file__).resolve().parents[4] / "alembic.ini"))


def test_auth_upgrade_preserves_legacy_identity_and_is_atomic(import_database):
    config = configuration()
    with import_database.engine.begin() as connection:
        config.attributes["connection"] = connection
        command.downgrade(config, "f31a6e208b47")
        connection.exec_driver_sql(
            "INSERT INTO users(user_id,created_at) VALUES (41,'2020-01-01T00:00:00Z')"
        )
        connection.exec_driver_sql("CREATE TABLE ix_user_sessions_expires_at (probe integer)")
    before = snapshot(import_database)
    with pytest.raises(DBAPIError):
        with import_database.engine.begin() as connection:
            config.attributes["connection"] = connection
            command.upgrade(config, "head")
    assert snapshot(import_database) == before
    with import_database.engine.begin() as connection:
        connection.exec_driver_sql("DROP TABLE ix_user_sessions_expires_at")
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
        command.upgrade(config, "head")
        row = connection.execute(
            text("SELECT user_id,created_at,email,password_hash FROM users")
        ).one()
        assert row.user_id == 41 and row.created_at.year == 2020
        assert row.email is None and row.password_hash is None
        assert connection.scalar(text("SELECT count(*) FROM user_sessions")) == 0
        assert connection.scalar(text("SELECT count(*) FROM auth_attempts")) == 0
    after = snapshot(import_database)
    for table in before.keys() - {"users", "alembic_version", "ix_user_sessions_expires_at"}:
        assert before[table] == after[table]


@pytest.mark.parametrize("records", ["account", "legacy_session", "attempt"])
def test_auth_downgrade_refuses_loss(import_database, records):
    with import_database.engine.begin() as connection:
        if records == "account":
            connection.exec_driver_sql(
                "INSERT INTO users(email,password_hash) VALUES ('kept@example.com','kept hash')"
            )
        elif records == "legacy_session":
            identity = connection.scalar(text("INSERT INTO users DEFAULT VALUES RETURNING user_id"))
            connection.execute(
                text(
                    "INSERT INTO user_sessions(user_id,token_hash,expires_at) "
                    "VALUES (:id,:hash,now()+interval '24 hours')"
                ),
                {"id": identity, "hash": "a" * 64},
            )
        else:
            connection.execute(
                text("INSERT INTO auth_attempts VALUES (:bucket,now(),1)"), {"bucket": "b" * 64}
            )
    before = snapshot(import_database)
    config = configuration()
    with pytest.raises((RuntimeError, DBAPIError)):
        with import_database.engine.begin() as connection:
            config.attributes["connection"] = connection
            command.downgrade(config, "f31a6e208b47")
    assert snapshot(import_database) == before


def test_auth_migration_lock_failure_preserves_records(import_database):
    config = configuration()
    with import_database.engine.begin() as holder:
        holder.exec_driver_sql("LOCK TABLE users IN ACCESS SHARE MODE")
        before = snapshot(import_database)
        with pytest.raises(DBAPIError) as caught:
            with import_database.engine.begin() as contender:
                contender.exec_driver_sql("SET LOCAL lock_timeout='100ms'")
                config.attributes["connection"] = contender
                command.downgrade(config, "f31a6e208b47")
        assert caught.value.orig.sqlstate == "55P03"
        assert snapshot(import_database) == before
