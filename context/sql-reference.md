# SQL and psycopg reference

The SQL you've been learning for this project: creating tables, writing data, transactions, and running SQL from Python. Examples use a made-up `library.books` table unless noted.

## DDL vs DML

| | DDL (Data Definition Language) | DML (Data Manipulation Language) |
|---|---|---|
| does | defines **structure** | changes **data** |
| statements | `CREATE`, `ALTER`, `DROP` | `INSERT`, `UPDATE`, `DELETE`, upsert |
| in this project | `sql/001_create_raw.sql`, run once | `ingest/load.py`, run every load |

## DDL: creating and changing tables

```sql
CREATE SCHEMA IF NOT EXISTS library;

CREATE TABLE IF NOT EXISTS library.books (
    isbn      text        NOT NULL,
    copy_no   int         NOT NULL,
    info      jsonb       NOT NULL,
    added_at  timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (isbn, copy_no)
);
```

| piece | meaning |
|---|---|
| `NOT NULL` | must always have a value (primary key columns are NOT NULL automatically) |
| `DEFAULT now()` | used when an INSERT leaves the column out; only on INSERT, never on UPDATE |
| `PRIMARY KEY (a, b)` | no two rows share (a, b). It also creates an index (`books_pkey`), which makes lookups and `ON CONFLICT` fast. |
| `IF NOT EXISTS` | skip quietly if the name already exists, so the file can be rerun. **It only checks the name:** changing the file won't change an existing table. |

Changing a table that already exists:
```sql
DROP TABLE library.books;                                   -- delete table AND its data (dev only)
ALTER TABLE library.books ALTER COLUMN info SET NOT NULL;   -- change in place
ALTER TABLE library.books ADD COLUMN notes text;
```
**Migrations:** numbered files (`001_...`, `002_...`) that are never edited once applied. Changes go in a new file. In enterprise, tools like Flyway, Alembic or dbmate apply them from CI/CD and record which have run.

## DML: writing data

**Insert.** Columns you leave out get their DEFAULT (or NULL):
```sql
INSERT INTO library.books (isbn, copy_no, info)
VALUES ('978-0', 1, '{"pages": 412}');
```
- Text values go in single quotes `'...'`. Double quotes are for *names*.
- jsonb is written as a quoted string: `'{}'`, `'{"a": 1}'`.

**Upsert** (insert, or update if the key already exists):
```sql
INSERT INTO library.books (isbn, copy_no, info)
VALUES ('978-0', 1, '{"pages": 500}')
ON CONFLICT (isbn, copy_no) DO UPDATE
SET info     = EXCLUDED.info,
    added_at = now();
```
- The `ON CONFLICT (...)` columns must **exactly match** a primary key or unique constraint.
- `EXCLUDED` = the row you just tried to insert. `EXCLUDED.info` is the new value.
- **Set the timestamp yourself:** DEFAULT doesn't apply on update.
- `DO NOTHING` instead of `DO UPDATE` keeps the old row. In this project, use `DO UPDATE`, so that empty shift payloads can be replaced later.
- A new key → a new row. An existing key → that row is updated. So it stores one row per key, and reruns never create duplicates.

**Delete.** ⚠️ Always with `WHERE`; without it, every row is deleted:
```sql
SELECT * FROM library.books WHERE isbn = '978-0';   -- check first
DELETE FROM library.books WHERE isbn = '978-0';     -- then swap SELECT * for DELETE
```

## Transactions

```sql
BEGIN;       -- start a draft; nothing is permanent yet
...          -- statements run inside the draft
COMMIT;      -- save the draft
ROLLBACK;    -- or throw it away, as if it never happened
```
- Postgres DDL is transactional too, which is what makes the dry run possible (BEGIN, the file, ROLLBACK).
- If an error happens partway through, the transaction can be rolled back: you never keep half the work.

## psql

| command | does |
|---|---|
| `docker compose exec db psql -U postgres` | open psql (from bash, at `$`) |
| `\q` | quit |
| `\dn` | list schemas |
| `\dt raw.*` | list tables in `raw` |
| `\d raw.<table>` | describe a table: columns, types, defaults, primary key |
| `\x` | toggle expanded output (good for wide jsonb rows) |
| `\e` | edit the current query in `$EDITOR` |
| `\r` | clear a half-typed query |

- **A SQL statement only runs when it ends with `;`.** The prompt `postgres-#` (with a `-`) means psql is waiting for one.
- Backslash commands run in psql, not bash. `$` is bash; `postgres=#` is psql.
- Running a file, and the dry run, are covered in `next-session.md` → "Running a SQL file".

## From Python: psycopg (version 3)

```python
import psycopg
from psycopg.types.json import Jsonb
from ingest.config import get_conn_info

SQL = "INSERT INTO library.books (isbn, copy_no, info) VALUES (%s, %s, %s)"

with psycopg.connect(**get_conn_info()) as conn:        # BEGIN ... COMMIT (ROLLBACK on error)
    conn.execute(SQL, ("978-0", 1, Jsonb({"pages": 412})))
    row = conn.execute("SELECT count(*) FROM library.books").fetchone()   # (1,)
```

| piece | meaning |
|---|---|
| `**get_conn_info()` | unpacks the dict into `host=..., port=..., ...` keyword arguments |
| `with ... as conn:` | commits when the block ends, rolls back on an error, and closes the connection |
| `%s` | a slot for a value, filled **in order** from the tuple. No quotes around it, even for text. |
| `Jsonb(d)` | sends a Python dict as jsonb |
| cursor | a handle on a query's results: `conn.execute(...)` returns one |
| `.fetchone()` / `.fetchmany(n)` / `.fetchall()` | the next row (a tuple, or `None`) / the next n rows / all remaining rows |
| `(0,)` | a one-item tuple; `row[0]` gets the value |

- **Never build SQL with f-strings.** `%s` handles quoting (O'Reilly), types, and SQL injection.
- A `.sql` file containing `%s` can be read with `Path(...).read_text()` and passed to `execute`, but psql can't run it directly, because `%s` isn't SQL.
- **psycopg2 (older, common in tutorials):** `import psycopg2`, `cur = conn.cursor(); cur.execute(...)`, `psycopg2.extras.Json`. Its `with conn:` commits but does **not** close the connection. Same `%s` placeholders.
