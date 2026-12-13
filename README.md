# JobScout

JobScout is a Python 3.11+ CLI for discovering, scoring, deduplicating and
persisting public job vacancies. It is designed so the engine can later be
used behind FastAPI without moving scraping logic into the CLI layer.

## Current live sources

The default search uses these public endpoints:

- Remotive public remote jobs API
- Remote OK public API
- Arbeitnow public job-board API

`python-jobspy` is an optional adapter for currently supported JobSpy boards;
install it with `pip install -e ".[jobspy]"`. The `jobscout sources` command
reports implemented adapters. A source failure is shown in the search report
and does not discard successful source results. JobScout does not fake results.
JobSpy defaults to Indeed only. LinkedIn is opt-in via `JOBSPY_SITES=linkedin`
and may still return HTTP 429; JobScout does not bypass that restriction.

## Install

PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

Linux/macOS:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

Copy `.env.example` to `.env` when changing defaults. No API key is required
for the default sources. Playwright is not required by the MVP; if a future
adapter needs it, install `pip install -e ".[playwright]"` and run
`playwright install`.

## Usage

```text
jobscout search --keyword "Frontend Developer" --location Nigeria --limit 25
jobscout search --keyword "Customer Service" --location Kaduna --days 7
jobscout search --keyword "React Developer" --remote --export csv
jobscout search --keyword "Accessibility Engineer" --location Nigeria --mode deep
jobscout jobs --status unverified
jobscout show JOB_ID
jobscout export --format xlsx
jobscout sources
jobscout doctor
jobscout saved save frontend-remote --keyword "Frontend Developer" --location Nigeria
jobscout track JOB_ID Applied --notes "Submitted through employer page"
```

The database is `data/jobscout.db`; reports are written to `exports/`.
Searches are asynchronous across sources, retain partial results, and store
the original listing and application URLs. The MVP marks API-returned jobs as
`unverified`; it does not claim that an accessible URL proves a vacancy is
active.

### Whole-web discovery

Use `--mode deep` to query the configured web-search provider in addition to
the public job APIs. Configure one provider in `.env`:

```dotenv
SEARCH_PROVIDER=brave
BRAVE_SEARCH_API_KEY=your_key_here
```

`serper` and `serpapi` are also supported. Web discovery searches indexed
public pages, fetches only bounded result URLs, and extracts Schema.org
`JobPosting` data where available. It is not a guarantee of every page on the
internet; private, blocked, unindexed, and CAPTCHA-protected pages remain out
of scope.

## Safety and limitations

Only public endpoints are used. The project does not bypass authentication,
CAPTCHA, robots/terms restrictions, or private networks, and never submits job
applications. Network verification is intentionally conservative. Direct
company career pages, Nigerian board adapters, notifications, scheduling,
bounded web crawling, and richer migration history are extension points for
subsequent phases rather than claims about current integration.

See `docs/` for architecture, configuration, CLI, source integration,
automation, troubleshooting, and source status.
