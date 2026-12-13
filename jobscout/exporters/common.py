from __future__ import annotations

import csv
import html
import json
from pathlib import Path

from jobscout.schemas.job import Job


def rows(jobs: list[Job]) -> list[dict]:
    return [job.as_dict() for job in jobs]


def safe_cell(value: object) -> object:
    if isinstance(value, str) and value[:1] in {"=", "+", "-", "@"}:
        return "'" + value
    return value


def export_csv(jobs: list[Job], path: Path) -> Path:
    data = rows(jobs)
    fields = list(data[0].keys()) if data else ["id", "title", "company", "job_url"]
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for item in data:
            writer.writerow(
                {
                    key: safe_cell(
                        json.dumps(value, ensure_ascii=False) if isinstance(value, list) else value
                    )
                    for key, value in item.items()
                }
            )
    return path


def export_json(jobs: list[Job], path: Path) -> Path:
    path.write_text(json.dumps(rows(jobs), ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def export_excel(jobs: list[Job], path: Path) -> Path:
    from openpyxl import Workbook
    from openpyxl.worksheet.table import Table, TableStyleInfo

    data = rows(jobs)
    fields = list(data[0].keys()) if data else ["id", "title", "company", "job_url"]
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Jobs"
    sheet.append(fields)
    for item in data:
        sheet.append(
            [
                safe_cell(
                    json.dumps(item.get(key), ensure_ascii=False)
                    if isinstance(item.get(key), list)
                    else item.get(key)
                )
                for key in fields
            ]
        )
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    if data:
        table = Table(displayName="JobsTable", ref=sheet.dimensions)
        table.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
        sheet.add_table(table)
    for column in sheet.columns:
        letter = column[0].column_letter
        sheet.column_dimensions[letter].width = min(
            max(max(len(str(cell.value or "")) for cell in column) + 2, 12), 40
        )
    workbook.save(path)
    return path


def export_html(jobs: list[Job], path: Path, title: str = "JobScout results") -> Path:
    cards = []
    for job in jobs:
        company = html.escape(job.company or "Unknown employer")
        location = html.escape(job.location or "Location unknown")
        application_url = html.escape(str(job.application_url or job.job_url), quote=True)
        cards.append(
            f"<article><h2>{html.escape(job.title)}</h2>"
            f"<p><strong>{company}</strong> · {location}</p>"
            f"<p>Source: {html.escape(job.source)} · Relevance: {job.relevance_score:.0f} · "
            f"Status: {html.escape(job.status)}</p>"
            f'<p><a href="{application_url}">Apply / view listing</a></p></article>'
        )
    content = "\n".join(cards) or "<p>No jobs found.</p>"
    page = f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><title>{html.escape(title)}</title>
<style>body{{font:16px system-ui;max-width:900px;margin:2rem auto;padding:0 1rem}}
article{{border:1px solid #ccc;padding:1rem;margin:1rem 0}}a{{color:#0645ad}}</style>
<main><h1>{html.escape(title)}</h1>{content}</main></html>"""
    path.write_text(
        page,
        encoding="utf-8",
    )
    return path
