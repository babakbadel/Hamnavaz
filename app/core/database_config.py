import re

from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError

from app.core.config import settings

# Accept exactly one URI, also when copied from a Neon psql or dotenv snippet.
# Do not evaluate shell text, expand variables or extract credentials from arbitrary text.
_PREFIX = re.compile(
    r"(?:(?:export[ \t]+)?DATABASE_URL(?:_UNPOOLED)?[ \t]*=[ \t]*"
    r"|psql[ \t]+(?:(?:-d[ \t]+|--dbname(?:=|[ \t]+)))?)"
)
_POSTGRES = re.compile(r"postgres(?:ql)?(?:\+psycopg)?://", re.I)


def _clean_uri(value: str) -> str:
    raw = value.strip().lstrip("\ufeff").strip()
    if not raw:
        raise ValueError("Invalid database URL (empty). Configure DATABASE_URL.")
    if "\n" in raw or "\r" in raw or "\0" in raw:
        raise ValueError("Invalid database URL (multiple lines). Use one PostgreSQL URI.")
    raw = _PREFIX.sub("", raw, count=1)
    if len(raw) >= 2 and raw[0] in ("'", '"', "`") and raw[-1] == raw[0]:
        raw = raw[1:-1].strip()
    if raw.startswith("sqlite:///"):
        return raw
    match = _POSTGRES.match(raw)
    if not match:
        issue = "unexpected wrapper" if _POSTGRES.search(raw) else "missing PostgreSQL scheme"
        raise ValueError(f"Invalid database URL ({issue}). Check DATABASE_URL.")
    if re.search(r"""[\s'"`<>]""", raw) or _POSTGRES.search(raw, match.end()):
        raise ValueError("Invalid database URL (extra text). Use one encoded PostgreSQL URI.")
    return match.group().lower() + raw[match.end() :]


def database_url(value: str) -> URL:
    """Parse server configuration without ever echoing connection details."""
    uri = _clean_uri(value)
    try:
        url = make_url(uri)
        if url.drivername in {"postgres", "postgresql"}:
            url = url.set(drivername="postgresql+psycopg")
        if url.drivername == "postgresql+psycopg" and not (url.host and url.database):
            raise ValueError
        return url
    except (ArgumentError, ValueError, TypeError):
        raise ValueError("Invalid database URL (URI fields). Check DATABASE_URL.") from None


def migration_url(application_url: str, unpooled_url: str | None) -> URL:
    url = database_url(application_url)
    if url.get_backend_name() == "postgresql":
        if unpooled_url:
            url = database_url(unpooled_url)
            if url.get_backend_name() != "postgresql":
                raise ValueError("DATABASE_URL_UNPOOLED must use PostgreSQL")
        if "-pooler" in (url.host or ""):
            raise ValueError("Migrations require DATABASE_URL_UNPOOLED with a direct Neon hostname")
    return url


DATABASE_URL = database_url(settings.DATABASE_URL)


def is_sqlite():
    return DATABASE_URL.get_backend_name() == "sqlite"


def is_postgres():
    return DATABASE_URL.get_backend_name() == "postgresql"
