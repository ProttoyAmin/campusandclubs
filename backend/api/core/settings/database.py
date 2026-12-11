"""
Database config helper shared by dev.py and prod.py.

Both environments run PostgreSQL and describe it with a single URL:

    postgresql://USER:PASSWORD@HOST:PORT/NAME?sslmode=require

dev.py reads DEV_DATABASE_URL (defaults to the Postgres container in
docker-compose.yml). prod.py reads PG_DATABASE_URL. They are separate on
purpose, so a local `migrate` can never run against the production database.
"""

from urllib.parse import parse_qsl, unquote, urlparse


def database_from_url(
    url: str,
    *,
    conn_max_age: int = 60,
    disable_server_side_cursors: bool = False,
) -> dict:
    if not url:
        raise RuntimeError("Database URL is empty. Set it in .env.local.")

    parsed = urlparse(url)
    if parsed.scheme not in ("postgres", "postgresql"):
        raise RuntimeError(f"Unsupported database scheme: {parsed.scheme!r}")

    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": unquote(parsed.path.lstrip("/")),
        "USER": unquote(parsed.username or ""),
        "PASSWORD": unquote(parsed.password or ""),
        "HOST": parsed.hostname or "",
        "PORT": str(parsed.port or ""),
        "OPTIONS": dict(parse_qsl(parsed.query)),
        # Reuse connections for up to `conn_max_age` seconds instead of
        # opening one per request, and check they are alive before reuse.
        "CONN_MAX_AGE": conn_max_age,
        "CONN_HEALTH_CHECKS": True,
        # Needed behind a transaction-mode pooler such as PgBouncer or
        # Neon's "-pooler" endpoint.
        "DISABLE_SERVER_SIDE_CURSORS": disable_server_side_cursors,
    }
