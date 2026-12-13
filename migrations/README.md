# Database migrations

JobScout creates its SQLite schema automatically on first use. The SQLAlchemy
models in `jobscout/database/models.py` are the source of truth for the current
schema. Alembic is included as a dependency so deployments can adopt revisioned
migrations as the schema evolves; the initial MVP intentionally keeps startup
friction low for a local CLI application.
