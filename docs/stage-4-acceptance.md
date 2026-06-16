# Stage 4 Acceptance

## Automated

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m mypy app
```

Expected: all commands pass.

## Migration

```powershell
.\.venv\Scripts\python.exe -m alembic downgrade 0004
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
```

Expected: current revision is `0005 (head)`.

## Manual API Flow

1. Generate copy with `POST /api/v1/generations`.
2. Submit feedback with `POST /api/v1/generated-contents/{id}/feedback`.
3. Confirm one style signal is reflected in `GET /api/v1/admin/dashboard`.
4. Confirm the selected expert shows task and signal counts in `GET /api/v1/admin/experts`.
5. Create or extract candidate memories.
6. Approve, reject, disable, or deprecate candidates with
   `POST /api/v1/admin/memories/bulk-transition`.
7. Preview expert routing with `POST /api/v1/admin/experts/route-preview`.

## Expected Behavior

- Feedback creates a durable style signal tied to the generated content and selected expert.
- Good feedback increases the expert signal score; bad feedback decreases it; neutral feedback is
  tracked without changing score.
- Candidate memories still require manual approval before they affect generation.
- Bulk memory transitions record normal memory events and return missing IDs separately.
- Expert listing exposes routing, style rules, usage count, and feedback signal summary.
- Route preview can be used to verify new experts before real generation.

## External Integration Status

- Stage 4 does not require new external services.
- MySQL migration through `0005` must pass before using the admin APIs on the real database.
- DeepSeek and Baidu Qianfan remain operational dependencies for generation and web search, but the
  admin dashboard itself only reads local database state.
