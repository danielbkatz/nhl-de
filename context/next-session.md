# Next session: design the raw table

Dec 27, 2026

> **Update, Jan 1, 2027: start here.**
> - **Done:**
>   - The raw design is in `plans-for-tables/hockey-raw-plans.md`, and `sql/001_create_raw.sql` holds the DDL.
>   - `ingest/config.py`, tested by `tests/test_config.py` (`uv run pytest -v`).
>   - The project is installable, so `ingest` imports from anywhere.
>   - Debug configurations are in `.vscode/launch.json`.
> - **Next, in order:**
>   1. Start Docker Desktop, run `docker compose up -d`, and check that `\dt raw.*` shows **3** tables. If it shows only 1, do the real run of 001 (see "Running a SQL file" at the end of this doc).
>   2. Write the `ingest/load.py` smoke test: connect with `psycopg.connect(**get_conn_info())`, run `SELECT count(*) FROM raw.game_center_response`, and print the result. Expect `(0,)`. Run it with `uv run python -m ingest.load`.
>   3. Load one cached JSON file with an upsert (`%s` placeholders, `Jsonb(...)`).
>   4. Loop over the whole cache, then count, load again, and count again to check idempotency.
> - **SQL and psycopg reference:** `context/sql-reference.md` (DDL, upsert, transactions, psql commands, `%s` placeholders, cursors).
> - The sections below are the original Dec 27 notes, kept for background.

## Where you are

- **Phase 0 (mostly done):** you know the shape of the schedule, teams and play-by-play data. `notebooks/explore.ipynb` has a cached fetch function (`game_center_call`) that saves each response to `data/raw/<game_id>/<endpoint>.json`.
- **Phase 1, steps 1–2 (done):** Postgres runs in Docker through `compose.yaml`. The data lives in the `nhl-de_pgdata` volume, so it survives `docker compose down` / `up`. The password is in `.env`, which git ignores.
- **Shift charts are on hold.** You'll come back to them after Phase 1. See the "Order change" note under Phase 1 in the project guide.

Before you start: run `docker compose up -d`, then `docker compose ps`, and check that `db` says "Up".

If you haven't yet, commit `compose.yaml` and `.env.example`. Run `git status` first and check that `.env` isn't listed.

## The task

**Design the raw table on paper: a `CREATE SCHEMA` + `CREATE TABLE` statement. Don't run it yet.** Bring the design to the next session and we'll check it against every source, including shifts.

## Why this table matters to the project

Everything after this point reads from it:

```
NHL API ──► loader (Python) ──► raw table ──► dbt staging ──► marts ──► models
                                 ▲ you are here
```

The raw table is a faithful copy of what the API sent you. It does three jobs:

1. **Source for everything downstream.** dbt reads raw, never the API, so you can rebuild staging and marts as often as you like with no API calls.
2. **Proof of what you received.** When a number looks wrong, you can check whether the NHL sent it that way or your transform broke it.
3. **A record of what's loaded.** "Which games do I have?" becomes a query.

Getting the design right now means shifts (a different API with a different shape) fit in later without a redesign.

## Key ideas

**One row = one API response.** The JSON isn't split into columns. A few columns describe the response, and one column holds the whole JSON. Splitting it is Phase 2's job.

```
| endpoint     | key        | payload                       | loaded_at        |
|--------------|------------|-------------------------------|------------------|
| play_by_play | 2026020579 | { ...the whole JSON file... } | 2026-12-27 20:00 |
```

**The API decides the grain, not you.** Whatever one call returns is one row:

| Endpoint | One call returns | One row is |
|---|---|---|
| play-by-play, boxscore | one game | one game |
| team season schedule | one team's season | one team-season |
| daily / weekly schedule | one date or week | one date or week |
| teams | the whole league | one snapshot |

**The key is "what you asked the API for," plus the endpoint.** Test: *"If I made this exact call again, which row would it replace?"*

**Duplication inside raw is fine.** Team schedules contain each game twice (home and away). Raw keeps all 32 responses; `stg_games` removes the duplicates in Phase 2. The two copies can disagree (one loaded at `FINAL`, the other at `OFF`), so staging needs a rule such as "latest `loaded_at` wins."

**`loaded_at`** records when the row was written. It's used to choose between conflicting copies, for freshness checks (Phase 5), and for debugging. It's not part of the key in the "latest only" design.

**Latest only vs keep every pull:** for Phase 1, choose *latest only*: re-loading replaces the row. That's what the "done when" test checks ("running it twice leaves the same row count").

## SQL you need (new to you: creating tables)

Example using a library, not your table:

```sql
CREATE SCHEMA library;                       -- a namespace, like a folder for tables

CREATE TABLE library.books (                 -- schema.table
    isbn        text        NOT NULL,        -- column name, type, rule
    copy_no     int         NOT NULL,
    title       text,
    details     jsonb,                       -- a whole JSON object in one column
    added_at    timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (isbn, copy_no)              -- these two together identify a row
);
```

| Piece | Meaning |
|---|---|
| `text`, `int`, `jsonb`, `timestamptz` | The type of value the column holds |
| `NOT NULL` | Must always have a value |
| `DEFAULT now()` | Value used when an insert doesn't give one. `now()` = current time. |
| `PRIMARY KEY (a, b)` | No two rows can share (a, b). Postgres rejects duplicates. This is what makes re-loading idempotent later. |

- **`jsonb`** stores JSON in a form Postgres can query, so dbt can pull fields out of it in Phase 2.
- **`timestamptz`** stores an exact moment (with time zone), so it can't be misread across machines or time zones.

## Decisions to make (write your answer and a one-line *why* for each)

1. **Columns:** which describing columns do you need besides `payload`? (Expect about four in total.)
2. **Types:** for each column.
3. **Primary key:** which columns together identify one API call?
4. **Key values per source:** game endpoints use the game ID. What's the key value for a team-season schedule? For the teams snapshot? One `key` column has to hold all of these. What type must it be, and what would a team-season value look like?
5. **Schedule source:** team-season schedules (32 calls, duplicates handled in staging) or by-date schedules (no duplicates, fits "load yesterday")? Pick one and note why.
6. **Schema:** why put this in a `raw` schema instead of `public`? (Hint: think about raw, staging and marts living side by side, and who should be allowed to read or change each.)

## How you'll know the design is good

- Shifts could be added as one more endpoint, with no new columns.
- Loading the same call twice would hit the primary key, not create a duplicate.
- You can answer "what is one row?" in one sentence.

## What comes after

3. ~~Design the raw table~~ → create it in Postgres (`docker compose exec db psql -U postgres`).
4. **Load from your JSON cache:** a Python script reads `data/raw/...` and inserts rows, with no API calls. Needs a Postgres driver: `uv add "psycopg[binary]"`.
5. **Make it idempotent:** `INSERT ... ON CONFLICT ... DO UPDATE`. Remember to also set `loaded_at = now()` in the update, because `DEFAULT` only applies on insert. Test: load, count, load again, count again.
6. **Connect it to the API:** your fetch function feeds the loader. Then the guide's steps 6–8 (config, loading by date, only `OFF` games).

## Command reference

| Command | Does |
|---|---|
| `docker compose up -d` | Start the database in the background |
| `docker compose ps` | Is it running? |
| `docker compose exec db psql -U postgres` | Open a SQL prompt in the database (`\q` to quit) |
| `docker compose logs db` | See what Postgres printed (start-up errors, etc.) |
| `docker compose down` | Stop it. Data is safe in the volume. |
| ⚠️ `docker compose down -v` | Stop **and delete the volume** (the whole database) |

In psql: `\dn` lists schemas, `\dt raw.*` lists tables in `raw`, and `\d raw.<table>` describes a table.

### Running a SQL file (run from the project folder; Docker Desktop must be running)

**Dry run**: run the file inside a transaction, list the tables, then undo everything:
```bash
{ echo 'BEGIN;'; cat sql/001_create_raw.sql; echo '\dt raw.*'; echo 'ROLLBACK;'; } \
  | docker compose exec -T db psql -U postgres -v ON_ERROR_STOP=1
```
- `{ ...; }` joins the four pieces (BEGIN, the file, the check, ROLLBACK) into one stream of text.
- `|` pipes that text into psql inside the container.
- `-T`: no interactive terminal, because the input comes from the pipe.
- `ON_ERROR_STOP=1`: stop at the first error.
- This works because Postgres DDL is transactional: `ROLLBACK` undoes the CREATEs.

**Real run:**
```bash
docker compose exec -T db psql -U postgres -v ON_ERROR_STOP=1 < sql/001_create_raw.sql
```

`IF NOT EXISTS` only checks the name. If you change a table that already exists, rerunning the file does nothing: drop it (dev only, while empty) or write an `ALTER TABLE` in a `002_...` file.
