# Architecture

`schemas` validates the boundary objects. `sources` contains independent
adapters returning `SourceResult`. `core.engine.SearchEngine` concurrently
queries adapters, scores and filters jobs, removes duplicates, detects basic
risk indicators, and persists results. `database` exposes SQLAlchemy models and
repositories. `exporters` produces CSV, JSON, Excel and escaped standalone HTML.
The CLI is a thin Typer orchestration layer.

SQLite uses foreign keys and WAL mode. All timestamps are UTC. Source content
is untrusted and is never evaluated as code.
