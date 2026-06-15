# Stage 0 Acceptance

## Automated

```powershell
python -m pytest
python -m ruff check .
python -m mypy app
```

Expected: all commands pass.

## Manual

```powershell
alembic upgrade head
uvicorn app.api.main:app --port 8000
```

Then open:

- `http://127.0.0.1:8000/health/live`
- `http://127.0.0.1:8000/health/ready`
- `http://127.0.0.1:8000/docs`

## Migration Rollback

```powershell
alembic downgrade base
```

This removes the stage 0 `system_events` table. Do not run it against an environment
containing data without a backup.

