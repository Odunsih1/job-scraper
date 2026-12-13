# CLI reference

`search` accepts repeated `--keyword` and `--location` options, `--days`,
`--mode`, `--remote`, `--limit`, `--min-score`, `--source`,
`--verified-only`, and `--export csv|json|xlsx|html`.

Use `--mode deep` to add search-engine discovery and bounded public-page
extraction. `quick` mode uses the configured job APIs and adapters only.

`jobs` reads persisted listings, `show` displays one JSON record, `export`
exports stored records, `sources` prints adapter status, `doctor` checks the
database, `history` lists searches, and `config` shows non-secret settings.
`saved save/list/run/delete` manages profiles, and `track` updates the manual
application tracker. No command submits an application.
