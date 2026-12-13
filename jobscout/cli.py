from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

from jobscout.config import Settings, ensure_directories
from jobscout.core.engine import SearchEngine
from jobscout.database.connection import Base, build_engine, session_factory
from jobscout.database.models import SearchHistory
from jobscout.database.repositories import SavedSearchRepository, track_application
from jobscout.exporters.common import export_csv, export_excel, export_html, export_json
from jobscout.schemas.search import SearchCriteria, SearchMode
from jobscout.sources.registry import build_sources, registry_status
from jobscout.utils.logger import configure_logging

app = typer.Typer(help="JobScout: discover, filter and track public job vacancies.")
console = Console()


def _settings() -> Settings:
    settings = Settings.from_env()
    ensure_directories(settings)
    configure_logging(settings.log_level)
    return settings


def _engine() -> SearchEngine:
    settings = _settings()
    return SearchEngine(settings, build_sources(settings))


@app.command()
def search(
    keyword: Annotated[list[str] | None, typer.Option("--keyword", "-k")] = None,
    location: Annotated[list[str] | None, typer.Option("--location", "-l")] = None,
    days: Annotated[int, typer.Option("--days")] = 7,
    mode: Annotated[SearchMode, typer.Option("--mode")] = SearchMode.QUICK,
    remote: Annotated[bool, typer.Option("--remote")] = False,
    limit: Annotated[int, typer.Option("--limit")] = 100,
    min_score: Annotated[float, typer.Option("--min-score")] = 0,
    source: Annotated[str | None, typer.Option("--source")] = None,
    export: Annotated[str | None, typer.Option("--export", help="csv, json, xlsx or html")] = None,
    include_unverified: Annotated[
        bool, typer.Option("--include-unverified/--verified-only")
    ] = True,
):
    """Search live sources and persist matching results."""
    settings = _settings()
    interactive = keyword is None and location is None
    keywords = keyword or [typer.prompt("Enter job role or keywords")]
    locations = location or []
    if interactive and typer.confirm("Filter by location?", default=False):
        locations = [typer.prompt("Enter preferred location (optional)")]
    criteria = SearchCriteria(
        keywords=keywords,
        locations=locations,
        days=days,
        mode=mode,
        remote=remote,
        limit=limit,
        minimum_score=min_score,
        source=source,
        include_unverified=include_unverified,
    )
    report = asyncio.run(SearchEngine(settings, build_sources(settings)).search(criteria))
    _print_report(report)
    if export:
        path = _export(report.jobs, export, keywords[0], locations[0] if locations else "anywhere")
        console.print(f"Exported to {path}")


def _print_report(report) -> None:
    title = (
        f"JobScout results ({len(report.jobs)} jobs; {report.new_jobs} new; "
        f"{report.duplicates_removed} duplicates removed)"
    )
    table = Table(title=title)
    for column in (
        "ID",
        "Job title",
        "Company",
        "Location",
        "Mode",
        "Posted",
        "Score",
        "Status",
        "Source",
    ):
        table.add_column(column)
    for job in report.jobs:
        table.add_row(
            str(job.id or "")[:12],
            job.title[:40],
            (job.company or "Unknown")[:25],
            (job.location or "Unknown")[:25],
            job.work_mode,
            str(job.date_posted.date() if job.date_posted else "unknown"),
            f"{job.relevance_score:.0f}",
            job.status,
            job.source,
        )
    console.print(table)
    failures = [result for result in report.source_results if result.error]
    if failures:
        console.print(
            "Source issues: " + "; ".join(f"{item.source}: {item.error}" for item in failures)
        )


def _export(jobs, kind: str, keyword: str, location: str) -> Path:
    stamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    stem = f"jobs_{keyword.replace(' ', '_')}_{location.replace(' ', '_')}_{stamp}"
    directory = Path("exports")
    directory.mkdir(exist_ok=True)
    kind = kind.lower().lstrip(".")
    if kind == "csv":
        return export_csv(jobs, directory / f"{stem}.csv")
    if kind in {"xlsx", "excel"}:
        return export_excel(jobs, directory / f"{stem}.xlsx")
    if kind == "html":
        return export_html(jobs, directory / f"{stem}.html")
    if kind == "json":
        return export_json(jobs, directory / f"{stem}.json")
    raise typer.BadParameter("Export must be csv, json, xlsx or html")


@app.command("jobs")
def jobs(status: Annotated[str | None, typer.Option("--status")] = None, limit: int = 100):
    """List jobs stored locally for offline searching."""
    engine = _engine()
    criteria = SearchCriteria(
        keywords=[""], minimum_score=0, include_unverified=True, limit=limit, active_only=False
    )
    stored = engine.stored_jobs(criteria)
    if status:
        stored = [job for job in stored if job.status == status]
    _print_stored(stored)


def _print_stored(stored):
    for job in stored:
        console.print(
            f"{job.id}  {job.title} — {job.company or 'Unknown'} [{job.status}] {job.job_url}"
        )


@app.command()
def show(job_id: str):
    """Show a stored job in detail."""
    job = _engine().get_job(job_id)
    if not job:
        raise typer.BadParameter("Job ID not found")
    console.print_json(data=job.as_dict())


@app.command()
def sources():
    """Show source implementation status."""
    for item in registry_status(_settings()):
        console.print(f"{item['name']}: {item['status']} — {item['description']}")


@app.command()
def export(format: Annotated[str, typer.Option("--format")] = "json", limit: int = 100):
    """Export locally stored jobs."""
    engine = _engine()
    jobs = engine.stored_jobs(SearchCriteria(keywords=[""], minimum_score=0, limit=limit))
    console.print(_export(jobs, format, "stored", "anywhere"))


saved_app = typer.Typer(help="Manage saved search profiles.")
app.add_typer(saved_app, name="saved")


@saved_app.command("save")
def saved_save(
    name: str,
    keyword: Annotated[list[str], typer.Option("--keyword", "-k")],
    location: Annotated[list[str] | None, typer.Option("--location", "-l")] = None,
):
    settings = _settings()
    with session_factory(settings.database_url)() as session:
        SavedSearchRepository(session).save(
            name, SearchCriteria(keywords=keyword, locations=location or [])
        )
    console.print(f"Saved search: {name}")


@saved_app.command("list")
def saved_list():
    settings = _settings()
    with session_factory(settings.database_url)() as session:
        for item in SavedSearchRepository(session).all():
            console.print(item.name)


@saved_app.command("run")
def saved_run(name: str):
    """Run a saved search profile against live sources."""
    settings = _settings()
    with session_factory(settings.database_url)() as session:
        criteria = SavedSearchRepository(session).get(name)
    if criteria is None:
        raise typer.BadParameter(f"Saved search not found: {name}")
    report = asyncio.run(SearchEngine(settings, build_sources(settings)).search(criteria))
    _print_report(report)


@saved_app.command("delete")
def saved_delete(name: str):
    """Delete a saved search profile."""
    settings = _settings()
    with session_factory(settings.database_url)() as session:
        deleted = SavedSearchRepository(session).delete(name)
    if not deleted:
        raise typer.BadParameter(f"Saved search not found: {name}")
    console.print(f"Deleted saved search: {name}")


@app.command()
def history(limit: int = 20):
    """Show recent local search history."""
    from sqlalchemy import select

    settings = _settings()
    with session_factory(settings.database_url)() as session:
        records = session.scalars(
            select(SearchHistory).order_by(SearchHistory.created_at.desc()).limit(limit)
        ).all()
        for record in records:
            console.print(f"{record.created_at}: {record.result_count} jobs — {record.criteria}")


@app.command()
def config():
    """Show effective non-secret configuration."""
    settings = _settings()
    console.print(f"database_url={settings.database_url}")
    console.print(f"default_country={settings.default_country}")
    console.print(f"default_timezone={settings.default_timezone}")
    console.print(f"request_timeout={settings.request_timeout}")
    console.print(f"max_concurrent_requests={settings.max_concurrent_requests}")
    console.print(f"jobspy_sites={','.join(settings.jobspy_sites) or 'none'}")


@app.command()
def track(job_id: str, status: str, notes: str | None = None):
    """Track an application manually; no applications are submitted."""
    settings = _settings()
    with session_factory(settings.database_url)() as session:
        track_application(session, job_id, status, notes)
    console.print("Application tracker updated")


@app.command()
def doctor():
    """Check configuration and database availability."""
    settings = _settings()
    engine = build_engine(settings.database_url)
    Base.metadata.create_all(engine)
    console.print(f"Database: OK ({settings.database_url})")
    console.print(f"Configured sources: {len(registry_status(settings))}")
