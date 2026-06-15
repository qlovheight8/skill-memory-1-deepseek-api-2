# Stage 1 Acceptance

## Automated

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m mypy app
```

## Manual API Flow

1. Run `alembic upgrade head`.
2. Start `uvicorn app.api.main:app --reload`.
3. Open `http://127.0.0.1:8000/docs`.
4. Create a script with `POST /api/v1/scripts`.
5. Add public and spoiler materials with `POST /api/v1/scripts/{id}/materials`.
6. Generate content with `POST /api/v1/generations`.
7. Submit feedback with `POST /api/v1/generated-contents/{id}/feedback`.

## Expected Behavior

- Five expert configurations load successfully.
- Script tags route to the correct expert.
- Writer context contains public material but excludes spoiler material.
- A generated draft containing exact spoiler material is blocked.
- Three variants and their trace data are stored.
- Feedback stores rating, reason tags, comments, and edited content.

## External Integration Status

- DeepSeek request reaches the official API but currently returns HTTP 402. Add account balance
  before manual generation acceptance.
- MySQL 8 project database and user are configured. Real MySQL connection and migrations through
  revision `0002` passed, including downgrade to `0001` and re-upgrade to `0002`.
