# Stage 2 Acceptance

## Automated

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m mypy app
```

Expected: all commands pass.

## Migration

```powershell
.\.venv\Scripts\python.exe -m alembic downgrade 0002
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
```

Expected: current revision is `0003 (head)`.

## Manual API Flow

1. Create a case with `POST /api/v1/cases`.
2. Extract it with `POST /api/v1/cases/{case_id}/extract`.
3. Confirm the original case is preserved with `GET /api/v1/cases`.
4. Confirm a candidate Memory appears with `GET /api/v1/memories?status=candidate`.
5. Generate copy while Memory is still candidate; it must not appear in writer context.
6. Approve Memory with `POST /api/v1/memories/{memory_id}/approve`.
7. Generate again; active Memory should be included in trace `memory_ids`.
8. Submit feedback with edited content.
9. Confirm one low-confidence `store_preference` candidate Memory is created, not active.

## Expected Behavior

- Original cases are never replaced by extracted insights.
- Case extraction creates `case_insights` and candidate `memory_items`.
- Candidate Memory does not affect generation.
- Approved active Memory participates in generation and appears in trace.
- Single feedback edit creates only candidate Memory.
- Disabled Memory no longer participates in generation.

## External Integration Status

- MySQL 8 migrations through `0003` passed, including downgrade to `0002` and re-upgrade.
- Stage 2 deterministic extraction does not require DeepSeek calls.

