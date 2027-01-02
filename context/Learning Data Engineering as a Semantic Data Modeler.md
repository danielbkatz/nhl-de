# Learning Data Engineering as a Semantic Data Modeler

Dec 8, 2026 · @Dank

## Goal: be the DE team's best downstream partner

The aim is not to become a data engineer. It's to understand the layer underneath the semantic model well enough to help the DEs: spot problems earlier, spec what you need precisely, and take on the modeling-heavy work they'd happily hand off.

Semantic modelers already have a big piece of DE: you think in grain, keys, joins, conformed dimensions and metric definitions. What's usually missing is the other half: how data arrives, how it's transformed and tested, and how pipelines fail. Learning that half makes you the person who can work on both sides of the boundary between the warehouse and the semantic layer.

## Where your work meets the DEs' work

The semantic layer sits directly on top of the tables data engineers build, so the two roles meet in the staging and marts layers. That shared zone is where a modeler can contribute most.

*Diagram: Modelers and data engineers meet at the staging and marts layers (data stack layers · who owns each)*

The further up the stack a task sits, the more DE-specific it is. Start in the shared zone and move upstream as your skills grow.

## Ways to help the DEs now

Start with the work that sits closest to what you already do. Each item below takes something off the DEs' plate or prevents rework, without needing pipeline access on day one.

| Contribution | What it looks like | Why DEs value it |
| --- | --- | --- |
| Write precise data requirements | For each new table: grain, primary key, required columns, joins to existing dimensions, freshness needed | Vague tickets ("we need sales data") are the biggest source of rework |
| Own the definitions of business logic | Document how each metric and dimension is calculated, and where that logic should live (warehouse vs semantic layer) | Stops the same logic being rebuilt slightly differently in several places |
| Propose data contracts | Agree column names, types, nullability and allowed values for the tables your model reads | Breaking changes get caught before they reach dashboards |
| Write data quality tests | Uniqueness, not-null, accepted values, referential integrity and row-count checks on the tables you depend on | You know what "wrong" looks like for the business better than anyone |
| Triage before escalating | When a number looks off, trace it back through the semantic layer and the SQL before filing a ticket | DEs get a precise bug report, not "the dashboard is broken" |
| Take on modeling-layer work | Build or review dimension and fact tables (often dbt models) under DE review | This is the work closest to your skills and the easiest for DEs to hand off |
| Document and maintain lineage | Keep descriptions and source-to-metric lineage current in the catalog or dbt docs | Documentation is usually the first thing a busy DE team skips |

Ask the DE lead which of these would help most. Offering one concrete thing (for example, "I'll write the tests for the tables behind the revenue model") lands better than a general offer to help.

## Skills to learn, in priority order

The order is chosen for a semantic modeler: the first skills pay off at work almost immediately, and the later ones matter mostly once you're touching pipelines.

1. **Advanced SQL.** Window functions, CTEs, deduplication with `ROW_NUMBER()`, and slowly changing dimensions. This is most of the transformation work DEs do, and it's the fastest way to read their code.
2. **dbt.** How teams organise SQL into staging, intermediate and mart layers, with tests and documentation alongside. If your company uses dbt, this is the most direct path to contributing. Its semantic layer (MetricFlow) also connects straight to your current work.
3. **Dimensional modeling, from the build side.** You know star schemas from the consumer side. Learn how facts and dimensions get built: surrogate keys, late-arriving data, and snapshotting history.
4. **Git and code review.** Branches, pull requests and reviewing someone else's SQL. This is how you'll actually contribute to a DE team's repository.
5. **Python for data.** Enough to call an API, read JSON and write a file or table. Most ingestion code is not much more complicated than that.
6. **Pipeline concepts.** Incremental loads, idempotency (a rerun doesn't duplicate data), backfills, and schema changes. These explain most "why is the data wrong today" incidents.
7. **Orchestration.** Airflow, Dagster or Prefect. Learn this last: it schedules and connects the steps above, so it only makes sense once you have steps.

Find out what your company's stack is (warehouse, transformation tool, orchestrator) and swap in those tools where they differ. The concepts carry over.

## Hands-on plan: the NHL project

The side project (`nhl-de`) practises each skill on real data, in the same order as the list above. Each stage ends with something that works, and the stack is small: Python, DuckDB and dbt, with no servers to run.

| Stage | Build | Skill it practises | Done when |
| --- | --- | --- | --- |
| 1. Extract | A Python script that pulls games, players and standings from the NHL API and saves raw JSON to disk | Python, APIs, JSON | One day of games is saved as files |
| 2. Load | Load the raw JSON into DuckDB tables | SQL, nested data | You can query raw games with SQL |
| 3. Model | dbt project with staging models, then `dim_player`, `dim_team`, `fct_player_game` | dbt, dimensional modeling | Facts join cleanly to dimensions at a clear grain |
| 4. Test | dbt tests for unique keys, not-null columns, accepted values and relationships | Data quality | `dbt test` passes, and fails when you break the data |
| 5. Make it repeatable | Fetch only new games; reruns don't create duplicates | Incremental loads, idempotency | Running the pipeline twice gives the same result |
| 6. Semantic layer | Define metrics such as points per game and save percentage on top of the marts | Your current skill, on your own models | Metrics match numbers on NHL.com |
| 7. Orchestrate | Schedule stages 1 to 5 daily in Dagster, Prefect or Airflow | Orchestration | It runs every morning without you |

Stage 6 is where the project connects back to your job. You'll have built the tables a semantic model sits on, which is exactly the boundary where you can help the DEs most.

## Core DE concepts, one step at a time

Learn one concept per step, then try it on small NHL data so it sticks. Each exercise runs on a laptop with Python and DuckDB.

| Step | Concept | What it means | Try it |
| --- | --- | --- | --- |
| 1 | Data lake vs warehouse | A lake stores raw files (JSON, Parquet) cheaply; a warehouse stores cleaned tables for querying | Keep raw API JSON in a `raw/` folder; build clean tables separately |
| 2 | File formats | JSON is row-based and readable; Parquet is columnar and compressed, so analytics read it much faster | Convert a season of games from JSON to Parquet; compare file size and query time |
| 3 | Query files directly | Engines like DuckDB run SQL straight on Parquet files, with no loading step | `SELECT * FROM 'games/*.parquet'` in DuckDB |
| 4 | Partitioning | Split files by a column (often date) so queries skip what they don't need | Write games as `games/season=2025/...`; query one season |
| 5 | Full load vs incremental load | A full load reprocesses everything; an incremental load fetches only what's new since the last run | Track the last game date fetched; only request newer games |
| 6 | Backfill | Loading all historical data once, usually slow, before switching to incremental runs | Backfill several past seasons, then run nightly increments |
| 7 | Idempotency | Running a job twice gives the same result, with no duplicates | Rerun the same day's load; check that row counts don't change |
| 8 | Change data capture (CDC) | Capturing inserts, updates and deletes in a source, not just new rows | Detect games whose scores or stats were corrected after first load |
| 9 | Batch vs streaming | Batch processes data on a schedule; streaming processes each event as it arrives | Read about live play-by-play as a stream; compare with nightly batch |
| 10 | Orchestration | A DAG of tasks with dependencies, schedules, retries and backfills (Airflow, Dagster) | Put steps 2 to 7 into one Dagster or Airflow DAG |
| 11 | Data quality and unit tests | Tests on code (pytest) and checks on data (uniqueness, nulls, ranges) | pytest for the ingest function; a check that fails on duplicate game IDs |
| 12 | Schema evolution | Handling new, renamed or removed fields without breaking the pipeline | Add a new API field; make the pipeline survive it |
| 13 | Semantic layer for people and AI | Definitions that say what the data means (metrics, relationships), so humans and AI tools query it correctly | Write definitions for points per game and save percentage; expose DuckDB plus those definitions to an AI assistant as tools (MCP) |

Steps 1 to 7 cover most everyday batch pipelines. Step 13 is where data engineering meets ontology work: the semantic layer is what makes AI answers over data reliable.

## Local setup notes (Windows + WSL)

The project runs in Ubuntu on WSL, with uv managing Python. These are the problems hit during setup and their fixes.

| Problem | Cause | Fix |
| --- | --- | --- |
| `-sh: uv: not found` at a `/mnt/host/c/...` prompt | The shell was Docker Desktop's internal `docker-desktop` distro, not a real Linux install | Install Ubuntu: `wsl --install -d Ubuntu`, then `wsl --set-default Ubuntu` |
| `uv: command not found` right after installing | `~/.local/bin` wasn't on PATH in the current shell | `source $HOME/.local/bin/env`; make sure `~/.bashrc` has that line |
| `.venv` exists but has no `bin/activate` | The venv was copied from Windows (it has `Scripts\` instead of `bin/`) | `rm -rf .venv`, then `uv venv --python 3.12` |

Other things to keep in mind:

- Keep the project in the Linux home folder (`~/dev/nhl-de`), not `/mnt/c/...`. Windows-mounted folders are slow and confuse file watchers.
- Add `.venv/` to `.gitignore`. Windows and WSL each need their own venv.
- Open the project with `code .` from Ubuntu. Check for the **WSL: Ubuntu** badge in VS Code, install the Python extension in WSL, and select `.venv/bin/python` as the interpreter.

## Learning resources: books plus hands-on

No single resource covers CDC, streaming, systems design and testing. Combine a conceptual map, a deep theory book and a hands-on course, and apply each idea to the NHL project and to work.

| Topic | *Fundamentals of Data Engineering* | Better for depth |
| --- | --- | --- |
| Change data capture (CDC) | Conceptual only | *Designing Data-Intensive Applications* (DDIA), plus Debezium hands-on |
| Streaming | Conceptual only | DDIA for theory; Kafka hands-on |
| Systems design | High level | DDIA, the standard text |
| Unit testing | Barely | *Python Testing with pytest* (Brian Okken), plus practice |
| Pipelines and orchestration in practice | No | Hands-on course and the NHL project |

- **[*Fundamentals of Data Engineering*](https://www.oreilly.com/library/view/fundamentals-of-data/9781098108298/)** (Reis and Housley): a tool-agnostic map of the data engineering lifecycle and its "undercurrents" (DataOps, orchestration, security, software engineering). Almost no code. Skim it in a couple of weeks for vocabulary and orientation.
- **[*Designing Data-Intensive Applications*, 2nd edition](https://martin.kleppmann.com/2026/03/24/designing-data-intensive-applications-2e.html)** (Kleppmann and Riccomini, O'Reilly, March 2026): the deep theory of replication, CDC, streams, consistency and trade-offs between data systems. Read one chapter at a time alongside hands-on work.
- **[DataTalksClub Data Engineering Zoomcamp](https://datatalks.club/courses/de-zoomcamp)**: free and self-paced. Covers Docker, Terraform, BigQuery, dbt, Spark and Kafka. Uses Google Cloud rather than AWS, but the concepts carry over.
- ***Python Testing with pytest*** (Brian Okken): practical unit testing for Python.

Suggested order:

1. Skim *Fundamentals* for the map.
2. Work through the Zoomcamp modules on Docker and Terraform, orchestration, and streaming.
3. Read DDIA in parallel, as the theory behind what you build.
4. Apply each idea:
   - Write pytest tests for the NHL ingest functions.
   - Build incremental loads (fetch only games that changed since the last run) as a simple version of CDC.
   - At work, look at how the DAGs handle new vocabulary releases, which is CDC in practice.

First testing exercise tied to work: a pytest test that runs one SPARQL check against a tiny rdflib fixture graph and asserts that it catches a planted violation.

## Next steps

- [ ] Ask the DE lead which contribution from the table above would help most, and offer one specific thing
- [ ] Find out the company stack: warehouse, transformation tool (dbt?), orchestrator, catalog
- [ ] Get read access to the DE team's repository and read the models behind one semantic model you own
- [ ] NHL project, stage 1: script that saves one day of games as JSON
- [ ] NHL project, stage 2: load it into DuckDB and query it

## AI and data: MCP and ontologies

MCP (Model Context Protocol) is an open standard for giving AI assistants tools: functions they can call to reach data. One MCP server works with any AI app that supports MCP, so a tool is built once, not once per app.

A typical question-answering flow over data:

1. The user asks: "Who had the most points per game this season?"
2. The AI calls `get_schema()` to see the tables and columns.
3. It calls `get_definitions()` to learn what "points per game" means.
4. It writes SQL and calls `run_sql(...)`.
5. It reads the rows and answers in plain language.

The definitions step matters most. Without it, the AI guesses what columns mean and makes subtle mistakes. A semantic layer or ontology gives it the real meanings, which is the same idea as the "semantic overlay" in the DuckDB and Dagster Reddit thread.

### Using an ontology in MCP

This is an active area. Common patterns:

| Pattern | What the tool does | Why it helps |
| --- | --- | --- |
| Describe first | Returns the ontology, or one class or property | The AI uses real predicates instead of inventing plausible ones that return zero rows |
| Read-only query | Runs SPARQL `SELECT`, `ASK`, `DESCRIBE`, `CONSTRUCT`; rejects updates | Answers questions without risk of changing the graph |
| Validate | Runs SHACL shapes and reports violations | Data quality checks the AI can run and explain |
| Ontology over SQL | Maps ontology concepts to relational tables | Meaning lives in the ontology; data stays in the warehouse |
| Concept lookup | Maps user words to concepts, synonyms and subclasses | Finds the right coded concept before querying |

Examples in the wild:

- [OpenMetadata ontology tools for AI agents](https://docs.open-metadata.org/v2.1.x/how-to-guides/ontology/ai-agents): `ontology_describe`, `sparql_query`, `shacl_validate`
- [MCP-over-SPARQL](https://ceur-ws.org/Vol-4293/paper15.pdf) (Sparna and CHU de Rouen): SPARQL tools for a drug knowledge graph
- [mcp-proto-okn](https://pypi.org/project/mcp-proto-okn/): an MCP server over NSF's open scientific knowledge graphs
- [AWS semantic layer sample](https://github.com/aws-samples/sample-semantic-layer-structured): an OWL ontology in Neptune that maps natural-language questions to SQL
- [NVIDIA Auto Ontology](https://www.marktechpost.com/2026/11/01/nvidia-auto-ontology-open-source-semantic-layer-ai-agents/): an open semantic layer, served over MCP, that grounds AI-written SQL

Project idea: a small MCP server over a tiny ontology with three tools, `describe_class`, `run_sparql` and `validate_shacl`, connected to Claude.

## Writing MCP tools

A tool has three parts: a name, a plain-English description that the AI reads to decide when to use it, and an input schema (the arguments and their types). In the Python SDK, the schema comes from type hints and the description from the docstring. Whatever the function returns goes back to the AI.

### A generic SQL tool

```python
from mcp.server.fastmcp import FastMCP
import duckdb

mcp = FastMCP("nhl-data")
con = duckdb.connect("nhl.duckdb", read_only=True)

@mcp.tool()
def run_sql(query: str, limit: int = 200) -> dict:
    """Run a read-only SQL query against the NHL warehouse.
    Call get_schema first to see tables and columns."""
    try:
        rel = con.sql(query)
        return {"columns": rel.columns, "rows": rel.limit(limit).fetchall()}
    except Exception as e:
        return {"error": str(e)}  # the AI reads the error and fixes its query

@mcp.tool()
def get_schema() -> str:
    """List every table and its columns with types."""
    return str(con.sql(
        "SELECT table_name, column_name, data_type FROM information_schema.columns"
    ).fetchall())

if __name__ == "__main__":
    mcp.run()
```

Design choices that matter:

- **Read-only connection**, so the AI can't change or drop data.
- **Row limit**, so a large result doesn't flood the AI's context.
- **Errors returned, not raised**, so the AI can read them and retry.
- **A description that guides behaviour**: "Call get\_schema first" changes what the AI does.

The SPARQL version is nearly identical, using rdflib's `Graph.query()`, and should reject SPARQL UPDATE.

### Why `run_sql` needs no Jinja or parameters

In a generic tool the AI writes the whole SQL string, so there's nothing to fill in.

- **Jinja** is templating for humans who reuse SQL (dbt's `{{ ref('stg_games') }}`). It's turned into plain SQL before running; the AI just writes the finished query.
- **Bound parameters** (`WHERE season = ?`) protect against SQL injection when you wrote the query and an outside value is inserted. When the AI controls the whole query, safety comes from read-only access, limited permissions, row limits and timeouts instead.

Parameters matter in the other design, where you write the SQL and the AI supplies only values:

```python
@mcp.tool()
def player_season_stats(player_name: str, season: str) -> list:
    """Goals, assists and points for one player in one season, e.g. season='2025-26'."""
    return con.execute(
        """SELECT player_name, SUM(goals), SUM(assists), SUM(goals + assists)
           FROM fct_player_game
           WHERE player_name = ? AND season = ?
           GROUP BY player_name""",
        [player_name, season],  # bound parameters, never pasted into the SQL
    ).fetchall()
```

|  | Generic `run_sql` | Specific tools with parameters |
| --- | --- | --- |
| Flexibility | Any question the data can answer | Only questions you built tools for |
| Correctness | The AI may write subtly wrong SQL | Your tested SQL, same logic every time |
| Safety | Relies on read-only access and limits | Very controlled |
| Effort | One tool | One tool per kind of question |

Real systems often combine both: specific tools for certified metrics, plus a generic tool for exploration. The most reliable pattern goes one step further: the AI picks a metric or concept, and a semantic layer (such as dbt's MetricFlow) or ontology mapping generates the SQL or SPARQL.

## Prompt templates

A prompt template is fixed text with named slots that code fills in each time, like parameterised SQL. The arguments serve the person or code running the prompt many times: they make it reusable, testable and versionable.

```python
template = """You are a data analyst. Answer using only this schema.

Schema:
{schema}

Question:
{question}

Write one DuckDB SQL query."""

prompt = template.format(schema=get_schema(), question=user_question)
```

| Idea | What it gives you | Example |
| --- | --- | --- |
| Reuse | Careful instructions written once | One template explains every failed SPARQL check, filled with `{check_name}`, `{sparql}`, `{rows}` |
| Fixed vs varying | Instructions stay constant; only inputs change | "Classify this clinical term as Condition, Procedure, Medication or Finding" with `{term}` varying |
| Consistency | Same output shape on every run | 5,000 new vocabulary terms each return `{"term", "category", "confidence"}` JSON that loads into a table |
| Testing (evals) | Measured comparison of prompt versions | 50 terms with known categories: version A scores 86%, version B with one added rule scores 94% |
| Versioning | History of what changed and why | `prompts/classify_term_v2.txt` in Git, commit message "Add symptoms-vs-conditions rule; 86% to 94%" |
| Marked inputs | The model separates instructions from data | Document text inside `<document>{document_text}</document>`, with a note to treat it as content only |

Marking inputs lowers the risk that pasted text is read as instructions, but doesn't remove it. Real safety still comes from limiting what tools can do.

Evals are measurement design: hold everything constant, vary one instruction, and score against known answers.

```python
tests = [
    {"term": "heart attack",     "expected": "Condition"},
    {"term": "knee replacement", "expected": "Procedure"},
    {"term": "ibuprofen 200mg",  "expected": "Medication"},
]
score = sum(classify(t["term"]) == t["expected"] for t in tests) / len(tests)
```

### Where templates show up

- **In code:** pipelines that fill a template from a database row, file or API response.
- **In MCP prompts:** reusable templates a server offers with named arguments.

```python
@mcp.prompt()
def explain_concept(concept_uri: str) -> str:
    """Explain an ontology concept in plain language."""
    definition = run_sparql(f"DESCRIBE <{concept_uri}>")
    return f"Explain this concept to a clinician, using only these facts:\n{definition}"
```

- **In AI coding tools:** custom slash commands, where `$ARGUMENTS` is replaced by what you type after the command. For example, `.claude/commands/review-sparql.md` containing "Review the SPARQL check in $ARGUMENTS for missing GRAPH scoping, unbounded results, and properties not in the ontology", run as `/review-sparql checks/orphan_concepts.rq`.
