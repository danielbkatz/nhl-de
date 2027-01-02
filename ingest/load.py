"""Load cached game-center JSON from data/raw into raw.game_center_response.

Each file becomes one row, keyed by (endpoint, game_id) taken from its path.
Loads are idempotent upserts, so re-running never duplicates rows.

Run:
    uv run python -m ingest.load --all
    uv run python -m ingest.load --game_id 2026020001 --endpoint boxscore
"""

import psycopg
from ingest.config import get_conn_info
from pathlib import Path
import json
import argparse
from psycopg.types.json import Jsonb


UPSERT_GAME_SQL = """
    INSERT INTO raw.game_center_response (endpoint, game_id, payload)
        VALUES(%s, %s, %s)
        ON CONFLICT (endpoint, game_id) 
        DO UPDATE SET
            payload = EXCLUDED.payload,
            loaded_at = now()
"""

RAW_DIR = Path(__file__).resolve().parent.parent/ "data" / "raw"

def connect_db():
    """Return a new Postgres connection. Use it as `with connect_db() as conn:`."""
    return psycopg.connect(**get_conn_info())


def create_path(game_id, endpoint):
    """Return the cache path for one game's endpoint: RAW_DIR/<game_id>/<endpoint>.json."""
    path = RAW_DIR/game_id/f"{endpoint}.json" 
    return path


def load_game_file(conn, game_id, endpoint, sql) -> None:
    """Read one cached JSON file and upsert it. Does not commit; the caller does.

    Args:
        conn: An open psycopg connection.
        game_id: NHL game ID as text, e.g. "2026020001".
        endpoint: "play_by_play", "boxscore" or "shift_chart_data".
        sql: The upsert statement (UPSERT_GAME_SQL).
    """
    path = create_path(game_id, endpoint)
    with open(path) as f:
        payload = json.load(f)
    conn.execute(sql, (endpoint, game_id, Jsonb(payload)))


def parse_args():
    """Parse arguments: --all, or both --game_id and --endpoint."""
    parser = argparse.ArgumentParser(description="provide endpoint and game_id variables largely for testing")
    parser.add_argument("--game_id", required=False)
    parser.add_argument("--endpoint", required=False, choices=["play_by_play", "boxscore", "shift_chart_data"])
    parser.add_argument("--all", action="store_true", help="Process all items?")


    args=parser.parse_args()
    
    if not args.all and (args.game_id is None or args.endpoint is None):
        parser.error("give --game_id and --endpoint, or use --all")

    return args

def game_load_main():
    """Load one file, or (--all) every cached file with a commit after each, then print the row count."""
    args = parse_args()
    game_id = args.game_id
    endpoint = args.endpoint

    
    sql = UPSERT_GAME_SQL

    
    
    if not args.all:
        with connect_db() as conn:
            load_game_file(conn, game_id, endpoint, sql)
            count = conn.execute("SELECT count(*) FROM raw.game_center_response").fetchone()
            print(count)
    else:
        with connect_db() as conn:
            for i, path in enumerate(sorted(RAW_DIR.glob("*/*.json")), start=1):
                game_id = path.parent.name
                game_endpoint = path.stem
                load_game_file(conn, game_id, game_endpoint, sql)
                conn.commit()
                if i % 100 == 0:
                    print(f"{i} files loaded")
            count = conn.execute("SELECT count(*) FROM raw.game_center_response").fetchone()
    
        print(count)

    
def main():
    """Entry point for `python -m ingest.load`."""
    game_load_main()
    

if __name__ == "__main__":
    main()