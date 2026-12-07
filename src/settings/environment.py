"""Explicit private sources and typed composition; never a global settings singleton."""

import os
import re
import socket
import stat
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from settings.base import ConfigurationError, boolean, port
from settings.core import POLICY_DEFAULTS as CORE_POLICY
from settings.core import CoreSettings, environment, log_level
from settings.database import DatabaseSettings, database_url

# Defaults used by the application's core settings.
POLICY_DEFAULTS = {**CORE_POLICY}

LOCAL_FILE = Path(__file__).resolve().parents[2] / ".env.local"

DIRECT_KEYS = frozenset(
    {
        "APP_ENV",
        "DATABASE_URL",
        "LOG_LEVEL",
        "OPENAPI_ENABLED",
        "HOST_APP_PORT",
        "FLASK_DEBUG",
        "SERVICE_API_TOKEN",
    }
)


def read_private(path: Path, keys: frozenset[str]) -> dict[str, str]:
    try:
        # Windows has no O_NOFOLLOW/O_NONBLOCK or POSIX owner/mode semantics.
        # Reject reparse-point symlinks before opening.
        if os.name == "nt" and path.is_symlink():
            raise OSError("symlink configuration")

        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)

        fd = os.open(path, flags)

        with os.fdopen(fd, encoding="utf-8") as stream:
            info = os.fstat(stream.fileno())

            invalid_private_file = not stat.S_ISREG(info.st_mode)

            if os.name != "nt":
                invalid_private_file |= info.st_uid != os.getuid() or bool(info.st_mode & 0o077)

            if invalid_private_file:
                raise ConfigurationError(
                    f"{path.name}: configuration must be a private regular file owned by this user."
                )

            content = stream.read()

    except FileNotFoundError:
        raise ConfigurationError(
            f"{path.name}: configuration is missing. Run make setup."
        ) from None

    except (OSError, UnicodeError):
        raise ConfigurationError(
            f"{path.name}: cannot read private configuration; symlinks are forbidden."
        ) from None

    result: dict[str, str] = {}

    for number, line in enumerate(content.splitlines(), 1):
        if not line or line.startswith("#"):
            continue

        key, separator, value = line.partition("=")

        if not separator or key not in keys or key in result or "\x00" in value:
            raise ConfigurationError(
                f"{path.name}:{number}: configuration requires unique supported KEY=value lines."
            )

        result[key] = value

    return result


def policy(values: Mapping[str, str]) -> dict[str, str]:
    if set(values) - POLICY_DEFAULTS.keys():
        raise ConfigurationError("Runtime policy contains unsupported keys.")

    result = {**POLICY_DEFAULTS, **values}

    result["LOG_LEVEL"] = log_level(result["LOG_LEVEL"])
    boolean(result["OPENAPI_ENABLED"])

    return result


@dataclass(frozen=True)
class Settings:
    core: CoreSettings
    database: DatabaseSettings

    def __post_init__(self) -> None:
        if not (
            isinstance(self.core, CoreSettings) and isinstance(self.database, DatabaseSettings)
        ):
            raise ConfigurationError("Settings require validated core and database groups.")


def load_application(values: Mapping[str, str] | None = None) -> Settings:
    source = os.environ if values is None else values
    mode = environment(source.get("APP_ENV", "local"))

    return Settings(
        CoreSettings(
            mode,
            log_level(source.get("LOG_LEVEL", CORE_POLICY["LOG_LEVEL"])),
            boolean(source.get("OPENAPI_ENABLED", "false")),
            port(source.get("HOST_APP_PORT", "5100"), "HOST_APP_PORT"),
            source.get("SERVICE_API_TOKEN", ""),
        ),
        DatabaseSettings(database_url(source.get("DATABASE_URL", ""))),
    )


# Persistent development configuration.
DEVELOPMENT_DEFAULTS = {
    "APP_PORT": "5100",
    "POSTGRES_PORT": "55432",
    **POLICY_DEFAULTS,
    "API_FOOTBALL_KEY": "",
}

DEVELOPMENT_KEYS = frozenset(DEVELOPMENT_DEFAULTS) | {"POSTGRES_PASSWORD"}


def local_values(path: Path | None = None) -> dict[str, str]:
    values = {
        **DEVELOPMENT_DEFAULTS,
        **read_private(path or LOCAL_FILE, DEVELOPMENT_KEYS),
    }

    # Literal, unquoted values only.
    for key, value in values.items():
        if not re.fullmatch(r"[a-zA-Z0-9_./:@+\-]*", value):
            raise ConfigurationError(f"{key} must be an unquoted literal without whitespace.")

    if not re.fullmatch(
        r"[a-zA-Z0-9_-]+",
        values.get("POSTGRES_PASSWORD", ""),
    ):
        raise ConfigurationError("POSTGRES_PASSWORD must be nonempty and URL-safe; preserve it.")

    for key in ("APP_PORT", "POSTGRES_PORT"):
        port(values[key], key)

    if len({int(values["APP_PORT"]), int(values["POSTGRES_PORT"])}) != 2:
        raise ConfigurationError("Application and PostgreSQL ports must be different.")

    policy({key: values[key] for key in POLICY_DEFAULTS})

    return values


def local_runtime(environ: Mapping[str, str] | None = None) -> dict[str, str]:
    source = os.environ if environ is None else environ

    if "APP_ENV" in source and source["APP_ENV"] != "local":
        raise ConfigurationError("Conflicting inherited APP_ENV; use local development settings.")

    values = local_values()

    runtime = {
        **values,
        "APP_ENV": "local",
        "DATABASE_URL": (
            "postgresql+psycopg://goalstats:"
            + values["POSTGRES_PASSWORD"]
            + "@127.0.0.1:"
            + values["POSTGRES_PORT"]
            + "/goal_stats_service_local"
        ),
        "HOST_APP_PORT": values["APP_PORT"],
        "FLASK_DEBUG": "0",
    }

    for key, value in runtime.items():
        if key in source and source[key] != value:
            raise ConfigurationError(f"Conflicting inherited {key}; use .env.local instead.")

    return runtime


def check_local_port() -> None:
    value = int(local_runtime()["HOST_APP_PORT"])

    with socket.socket() as probe:
        # Permit an immediate restart after closed connections.
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        try:
            probe.bind(("127.0.0.1", value))
        except OSError:
            raise ConfigurationError(
                f"Application port {value} is occupied. "
                "Stop the other application or change APP_PORT."
            ) from None


def load_local(environ: Mapping[str, str] | None = None) -> Settings:
    return load_application(local_runtime(environ))
