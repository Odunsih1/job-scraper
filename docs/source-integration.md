# Adding a source adapter

Implement the `JobSource` protocol in `jobscout/sources/`, return a
`SourceResult`, and convert only fields actually provided by the source into a
`Job`. Catch adapter-specific failures and return `available=False`. Register
the adapter in `jobscout/sources/registry.py`, add mocked tests, and update
`docs/source-status.md`. Respect the source's public access policy and rate
limits. Do not bypass CAPTCHA or authentication.
