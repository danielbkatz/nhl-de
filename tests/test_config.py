"""Tests for ingest.config."""

from ingest import config
import pytest
def test_defaults(monkeypatch):
    """With only the password set, every other setting falls back to its local default."""
    env_vars = ["PGHOST", "PGPORT", "PGUSER", "PGDATABASE"]
    monkeypatch.setenv("POSTGRES_PASSWORD", "example_password")

    for var in env_vars:
        monkeypatch.delenv(var, raising=False)

    assert  config.get_conn_info() == {
        "password": "example_password",
        "host": "localhost",
        "port": 5432,
        "user": "postgres",
        "dbname": "postgres",
    }


def test_missing_password(monkeypatch):
    """Without POSTGRES_PASSWORD, get_conn_info raises RuntimeError."""
    monkeypatch.delenv("POSTGRES_PASSWORD", raising=False)

    with pytest.raises(RuntimeError):
        config.get_conn_info()


    

    
