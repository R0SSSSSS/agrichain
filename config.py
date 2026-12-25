import os
import secrets
from dotenv import load_dotenv
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError
from sqlalchemy.pool import NullPool

if not os.getenv('VERCEL'):
    load_dotenv()


def local_test():
    return os.getenv("ETABO_LOCAL_TEST") == "1" and not os.getenv("VERCEL")


class SetupError(RuntimeError):
    """Only include safe configuration hints here, never the actual values."""


def settings():
    if local_test():
        return "sqlite:///:memory:", {}
    value = next((os.environ[k].strip() for k in
                  ('SUPABASE_DATABASE_URL', 'DATABASE_URL', 'POSTGRES_URL')
                  if os.getenv(k, '').strip()), '')
    problems = []
    if not value:
        problems.append("set SUPABASE_DATABASE_URL to a PostgreSQL connection string")
    if len(os.getenv('SECRET_KEY', '').strip()) < 32:
        problems.append("set SECRET_KEY to at least 32 random characters")
    if problems:
        raise SetupError("; ".join(problems))
    try:
        url = make_url(value)
        if url.get_backend_name() not in {"postgres", "postgresql"} or not url.host:
            raise ValueError()
        if url.port is not None and not 0 < url.port <= 65535:
            raise ValueError()
        url = url.set(drivername="postgresql+psycopg")
        # These pooler options are for other clients, not libpq.
        url = url.difference_update_query(["pgbouncer", "connection_limit", "supa"])
        if url.query.get("sslmode") not in {"verify-full", "verify-ca", "require"}:
            url = url.update_query_dict({"sslmode": "require"})
    except (ArgumentError, ValueError, TypeError, UnicodeError):
        raise SetupError("check the PostgreSQL URI, host and port in the deployment settings") from None
    return url, {"poolclass": NullPool, "connect_args": {"prepare_threshold": None, "connect_timeout": 8}}


class Config:
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = secrets.token_hex(32) if local_test() else None
    ADMIN_USERNAME = os.getenv("ADMIN_USERNAME") or "admin"
    ADMIN_MASTER_KEY = os.getenv("ADMIN_MASTER_KEY", "")
    MAX_CONTENT_LENGTH = 4 * 1024 * 1024
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = bool(os.getenv('VERCEL'))
