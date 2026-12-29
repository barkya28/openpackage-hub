# OpenPackage Hub

An open-source marketplace for discovering and publishing software packages. The first implementation is a modular monolith with a versioned FastAPI API, PostgreSQL as the source of truth, and S3-compatible artifact storage.

## Status

Phase 1 establishes architecture, repository structure, local services, and the initial relational model. Feature work is tracked in [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md).

## Development

Requires Python 3.12+, Docker Compose, and Git.

```powershell
docker compose up -d postgres redis minio
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
alembic upgrade head
uvicorn openpackage.main:app --reload
```

The API is served at `http://127.0.0.1:8000`; interactive OpenAPI documentation is at `/docs`.

## Configuration

Settings are read from environment variables (and an optional `.env` file). Copy `.env.example` for local development. Never commit real secrets.

## License

MIT. See [LICENSE](LICENSE).
