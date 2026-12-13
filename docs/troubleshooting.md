# Troubleshooting

Run `jobscout doctor` first. If a source is unavailable, inspect the source
issue printed after the results table; other sources continue independently.
Network restrictions, HTTP 403/429 responses, endpoint changes, and upstream
outages are reported as unavailable rather than converted into expired jobs.
Delete only a deliberately selected local database if a development schema is
stale, then rerun `jobscout doctor`.
