# NHL Data Engineering Project Guide

Dec 8, 2026 · @Dank

## Overview

The goal is one pipeline that pulls NHL data every night, stores it in clean tables, and feeds the xG and Bayesian line models, built in eight phases that each teach one data engineering skill.

By the end you will have:

- A containerized ingest job that loads play-by-play and shift charts from nhl-api-py
- Raw, staging and modeled tables, including inferred 5v5 line combinations
- Tests and a CI pipeline that runs on every push
- An Airflow DAG that runs daily and can backfill past seasons
- Data quality checks that catch missing or broken games
- A cloud version on S3, Lambda and Iceberg
- Your models running as the last step of the pipeline

How to use this guide: finish each phase's "done when" checks before moving on. Each phase builds on the one before, and skipping ahead (especially to Airflow) means debugging two new things at once. Phases 0 to 3 are the core; 4 to 7 can be reordered to suit what you want to learn.

## Project structure

The finished repo has one folder per pipeline stage, so each phase adds a folder rather than rewriting the last one.

```
nhl-pipeline/
├── README.md              # what it is, how to run it, architecture sketch
├── compose.yaml           # Postgres, ingest, later Airflow
├── Dockerfile             # image for ingest + transforms
├── pyproject.toml         # dependencies and tool config
├── .env.example           # settings template (never commit .env)
├── ingest/                # Phase 1: API -> raw tables
├── sql/                   # Phase 1: schema setup
├── transform/             # Phase 2: dbt project (staging, marts)
├── tests/                 # Phase 3: pytest unit tests
├── .github/workflows/     # Phase 3: CI
├── dags/                  # Phase 4: Airflow DAGs
├── quality/               # Phase 5: data checks
├── infra/                 # Phase 6: AWS setup (Terraform or notes)
├── models/                # Phase 7: xG + PyMC line model
└── notebooks/             # exploration only, never imported by the pipeline
```

| Layer | Lives in | Holds |
| --- | --- | --- |
| Raw | `raw` schema | API JSON exactly as returned, one row per game and endpoint |
| Staging | `staging` schema | One clean table per entity: games, events, shifts, players |
| Marts | `marts` schema | Analysis-ready tables: shots with features, line combos, line TOI |
| Model outputs | `models` schema | xG per shot, line ratings with uncertainty |

The starter repo from earlier (nhl-pipeline.zip) already covers the top of this tree through `ingest/` and `sql/`.

## Phase 0: Foundations

Set up a clean repo and learn the shape of the NHL data before building anything around it.

**Work on:**

1. Create a GitHub repo and a Python virtual environment (uv or venv). Commit early and often, with small commits.
2. In a notebook, pull 2 or 3 games with nhl-api-py: play-by-play, shift chart, boxscore. Save the JSON to disk.
3. Read the JSON by hand. Write down which fields you need: event type, coordinates, time, players on ice, shift start and end.
4. Write down the keys that join things: game ID, player ID, period, and game clock.
5. Find the awkward parts: time stored as "MM:SS" strings, period resets, shifts that cross intermissions, missing coordinates.

**You'll learn:** Git habits, reading API responses, thinking about grain (what one row means).

**Done when:** you can explain, without looking, what one row of play-by-play and one row of shift data represent, and how you'd join them.

## Phase 1: Containers and raw ingest

Get one game from the API into Postgres, running entirely in Docker, so the whole setup starts with one command on any machine.

**Work on:**

1. Install Docker Desktop. Run a Postgres container by hand first (`docker run`), connect to it, then stop it. Understand images, containers, ports and volumes.
2. Write a Docker Compose file with two services: Postgres and your ingest code.
3. Create a `raw` schema with one table: game ID, endpoint name, the JSON payload, and a loaded-at timestamp.
4. Write the ingest script: take game IDs as input, call the API, insert into the raw table.
5. Make it idempotent: loading the same game twice should update the row, not duplicate it.
6. Move settings (database URL, password) into environment variables and a `.env` file that git ignores.
7. Add a way to find game IDs for a date, so you can load "yesterday" instead of typing IDs.
8. Only load games whose `gameState` is `OFF` (official). `FINAL` games can still change: scoring corrections, and late shift data. Skip anything else and pick it up on a later run. Also handle `gameScheduleState` of `PPD` (postponed: same game ID, new date) and `CNCL` (cancelled).

**Order change (decided 2026-12-27):** do Phase 1 with simpler sources first (team schedules, teams, play-by-play), then go back to Phase 0 for shift charts (grain, keys, the event-to-shift time join) before Phase 2's line work. Keep the raw table generic (endpoint, key, payload, loaded_at) so shifts fit without a redesign.

**You'll learn:** Docker, Compose, environment config, idempotent loads, why you keep raw data untouched.

**Done when:** `docker compose up` on a fresh clone starts the database, and one command loads a full day of games. Running it twice leaves the same row count.

## Phase 2: Transformations and data modeling

Turn raw JSON into clean, joinable tables with dbt, ending with a table of inferred 5v5 line combinations.

**Work on:**

1. Install dbt with the Postgres adapter. Learn models, `ref()`, sources, and materializations (view vs table).
2. Build staging models: flatten the JSON into `stg_games`, `stg_events`, `stg_shifts`, `stg_players`. Convert clock strings to seconds elapsed in the game.
3. Decide each table's grain and primary key, and write it at the top of the model file.
4. Build `fct_shots`: every shot attempt with coordinates, distance, angle, shot type, strength state, and the skaters on ice.
5. Build the line inference: split the game into intervals where nobody changes, then group forwards who share ice time into lines. Output `fct_line_shifts` (line, start, end, strength).
6. Build `agg_line_toi`: total 5v5 time per line combination per game and season.
7. Run `dbt docs generate` and look at the lineage graph.

**You'll learn:** SQL modeling, layered design (raw to staging to marts), dbt, thinking in grains and keys.

**Done when:** every forward line's total 5v5 TOI for a game roughly matches what NHL.com or Natural Stat Trick shows for that game.

## Phase 3: Testing and CI/CD

Make every push to GitHub automatically check your code and data logic, so you can change things without fear of breaking them.

**Work on:**

1. Add pytest unit tests for Python logic: clock parsing, game ID lookup, JSON flattening. Save a couple of real API responses as test fixtures so tests don't call the API.
2. Add dbt tests: `unique` and `not_null` on keys, `relationships` between tables, and a custom test that every 5v5 interval has exactly 5 skaters per team.
3. Add linting and formatting with ruff, and a pre-commit hook so it runs before each commit.
4. Write a GitHub Actions workflow: on every push, install dependencies, run ruff, run pytest, build the Docker image.
5. Extend CI to start a Postgres service, load your fixture games, run `dbt build`, and fail if any test fails.
6. Protect the main branch: work on branches and merge through pull requests only when CI is green.
7. Later (CD): on merge to main, push the Docker image to a registry (GitHub Container Registry or AWS ECR).

**You'll learn:** Unit vs data tests, test fixtures, GitHub Actions, branch workflow, image registries.

**Done when:** a pull request that breaks line inference shows a red X before you merge it.

## Phase 4: Orchestration with Airflow

Run the pipeline on a daily schedule with Airflow, with retries, dependencies between steps, and the ability to backfill past seasons.

**Work on:**

1. Run Airflow locally with its official Docker Compose setup, alongside your Postgres. Explore the UI: DAGs, runs, task logs.
2. Write a DAG with three tasks in order: find yesterday's games, ingest them, run `dbt build`.
3. Use the run's logical date instead of "today" in your code. This is what makes backfills work.
4. Add retries with a delay on the ingest task, since APIs fail sometimes.
5. Backfill: run the DAG for every day of last season. Watch for rate limits and add a pause between API calls if needed.
6. Split by game: one ingest task per game (dynamic task mapping), so one bad game doesn't block the rest.
7. Add a failure alert (email or a Slack webhook).

**You'll learn:** Scheduling, DAGs, logical dates, idempotency under re-runs, backfills, retries.

**Done when:** you can delete a week of data, trigger a backfill for that week, and get identical tables back.

Alternatives worth knowing: Dagster and Prefect do the same job with a more modern Python feel. Airflow is still the one most job listings ask for.

## Phase 5: Data quality and observability

Add checks that tell you when the data is wrong, not just when the code crashes, because a pipeline that runs fine on bad data is the most dangerous kind.

**Work on:**

1. Completeness: every scheduled game for a date was loaded, with both play-by-play and shifts.
2. Consistency: each team's shift time adds up to about 60 minutes (plus overtime) times the skaters on ice.
3. Freshness: alert if the newest game in the warehouse is more than 2 days old during the season.
4. Distribution checks: flag a game whose total xG or shot count is far outside the normal range.
5. Put these in dbt tests or a tool like Great Expectations or Soda, and run them as a DAG step after `dbt build`.
6. Keep a small `pipeline_runs` table: date, games loaded, rows per table, checks passed, run time. Chart it in a notebook or a simple dashboard (Metabase or Streamlit).

**You'll learn:** Data contracts, data tests vs code tests, monitoring, what "observability" means in practice.

**Done when:** you remove the shifts for one game by hand, and the next run flags it without you looking.

## Phase 6: Cloud with S3, Lambda and Iceberg

Move the raw layer to AWS so you learn serverless ingest and lakehouse tables, while keeping costs near zero.

**Work on:**

1. Create an AWS account, turn on MFA, and set a billing alert at a few dollars before anything else.
2. Create an S3 bucket. Change ingest to write raw JSON there, organized by date (`raw/play_by_play/date=2026-12-08/`).
3. Package the ingest as an AWS Lambda function. Trigger it daily with an EventBridge schedule.
4. Give the Lambda an IAM role that can only write to that one bucket. Learn why least privilege matters.
5. Write cleaned shots and shifts as Iceberg tables with PyIceberg and the AWS Glue catalog. Query them with Athena and with DuckDB on your laptop.
6. Try time travel: load a game, change it, then query the earlier snapshot.
7. Define the bucket, Lambda, role and schedule in Terraform so you can tear it all down and rebuild it.

**You'll learn:** S3, IAM, Lambda, event-driven scheduling, Iceberg and catalogs, infrastructure as code.

**Done when:** a nightly Lambda lands new games in S3 with no laptop involved, and `terraform destroy` removes everything cleanly.

Keep Postgres and dbt as they are. The cloud raw layer is a second path to learn on, not a rewrite.

## Phase 7: Plugging in the xG and line models

Make your models the last steps of the pipeline, so ratings update on their own as games come in.

**Work on:**

1. Move the xG model out of notebooks into `models/xg/`: a training script that reads `fct_shots` and a scoring script that writes xG per shot to the `models` schema.
2. Save trained models with a version and the date range they were trained on (MLflow, or just files named clearly).
3. Add a DAG task that scores new shots nightly. Retrain weekly or on demand, not every night.
4. Build the Bayesian line model input from `agg_line_toi` joined to xG for and against while each line is on the ice.
5. Run the PyMC fit as its own container and DAG task, weekly, since it's slow. Save posterior summaries (mean and credible interval per line), not the full trace.
6. Add model checks: convergence diagnostics (R-hat, divergences) pass, and xG calibration hasn't drifted.
7. Show results in a simple Streamlit app: top lines with uncertainty bars.

**You'll learn:** Separating training from scoring, model versioning, scheduling heavy jobs, MLOps basics.

**Done when:** a game played tonight shows up in your line ratings by the next weekly run, with no manual steps.

## Milestone checklist

- [ ] Phase 0: can explain the grain of play-by-play and shift data
- [ ] Phase 1: `docker compose up` + one command loads a day of games, idempotently
- [ ] Phase 2: line TOI matches a public source for a test game
- [ ] Phase 3: a broken PR shows a red X in CI
- [ ] Phase 4: a deleted week rebuilds identically from a backfill
- [ ] Phase 5: a missing game is flagged without you looking
- [ ] Phase 6: nightly Lambda lands data in S3; Terraform tears it down
- [ ] Phase 7: new games reach line ratings with no manual steps

## Portfolio tips

- Put an architecture diagram and a "run it in 3 commands" section at the top of the README.
- Keep a short `DECISIONS.md` noting why you chose things (Postgres over DuckDB, dbt over raw SQL). Interviewers ask about trade-offs.
- Write one blog post per two phases. Explaining it is how you find the gaps in what you know.
- Keep notebooks for exploring only. Anything the pipeline uses lives in a module with tests.
- Keep it on your personal machine and personal accounts, separate from work.
