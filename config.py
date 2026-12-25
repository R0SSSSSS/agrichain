import os
import secrets
from dotenv import load_dotenv
from sqlalchemy.engine import make_url
from sqlalchemy.pool import NullPool

if not os.getenv('VERCEL'):
    load_dotenv()


def settings():
    if os.getenv("ETABO_LOCAL_TEST") == "1" and not os.getenv("VERCEL"):
        return "sqlite:///:memory:", {}
    value = os.getenv("SUPABASE_DATABASE_URL") or os.getenv("DATABASE_URL")
    if not value or len(os.getenv('SECRET_KEY', '')) < 32:
        raise RuntimeError("Configure a Postgres URL and a random SECRET_KEY of at least 32 characters.")
    url = make_url(value.strip())
    if url.get_backend_name() not in {"postgres", "postgresql"}:
        raise RuntimeError("E-TABO requires a PostgreSQL connection.")
    url = url.set(drivername="postgresql+psycopg")
    if url.query.get("sslmode") not in {"verify-full", "verify-ca", "require"}:
        url = url.update_query_dict({"sslmode": "require"})
    return url, {"poolclass": NullPool, "connect_args": {"prepare_threshold": None, "connect_timeout": 10}}


class Config:
    SQLALCHEMY_DATABASE_URI, SQLALCHEMY_ENGINE_OPTIONS = settings()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)
    ADMIN_USERNAME = os.getenv("ADMIN_USERNAME") or "admin"
    ADMIN_MASTER_KEY = os.getenv("ADMIN_MASTER_KEY", "")
    MAX_CONTENT_LENGTH = 4 * 1024 * 1024
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = bool(os.getenv('VERCEL'))
