"""Database connection settings, read from the environment (.env)."""

import os
from dotenv import load_dotenv
from typing import Any

load_dotenv()

def get_conn_info()-> dict[str, Any]:
    """Return Postgres connection settings as keyword arguments for psycopg.connect().

    Reads PGHOST, PGPORT, PGUSER and PGDATABASE, defaulting to a local
    Postgres (localhost:5432, user and database "postgres"). The password
    comes from POSTGRES_PASSWORD and has no default.

    Returns:
        Dict with keys host, port, user, dbname and password.

    Raises:
        RuntimeError: If POSTGRES_PASSWORD is missing or empty.
    """
    password = os.environ.get("POSTGRES_PASSWORD")

    if not password:
        raise RuntimeError("POSTGRES_PASSWORD is not set in your environment. Add it to .env (see .env.example)")

    return {
        "password": password,
        "host": os.environ.get("PGHOST", "localhost"),
        "port": int(os.environ.get("PGPORT", "5432")),
        "user": os.environ.get("PGUSER", "postgres"),
        "dbname": os.environ.get("PGDATABASE", "postgres"),
    }


if __name__ == "__main__":
    get_conn_info()
