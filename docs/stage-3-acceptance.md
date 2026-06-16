# Stage 3 Acceptance

## Automated

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m mypy app
```

Expected: all commands pass.

## Migration

```powershell
.\.venv\Scripts\python.exe -m alembic downgrade 0003
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
```

Expected: current revision is `0004 (head)`.

## Manual API Flow

1. Index a document with `POST /api/v1/search/documents`.
2. Search similar documents with `GET /api/v1/search/similar?query=...`.
3. Query the configured search provider with `POST /api/v1/search/query`.
4. Create a script without public materials.
5. Generate with `allow_web_search=false`; search must not run.
6. Generate with `allow_web_search=true`; search results are saved and traced.
7. Confirm `trace.search_result_ids` contains used search result IDs.
8. Confirm potentially conflicting search snippets are excluded from writer context.

## Expected Behavior

- Local public material prevents unnecessary search.
- Missing public material plus `allow_web_search=true` triggers the configured search provider.
- Search results are stored with URL, provider, confidence, verification, and conflict status.
- Unverified non-conflicting search snippets may supplement writer context.
- Potentially conflicting search snippets are stored but excluded from writer context.
- Generation sources record search results actually used for the task.
- Similarity search returns related indexed documents.

## External Integration Status

- MySQL 8 migrations through `0004` passed, including downgrade to `0003` and re-upgrade.
- No live external search API is configured yet. `WEB_SEARCH_PROVIDER=fixture` can be used for
  local acceptance; a real provider can replace it through the provider interface.
- Qdrant is deferred because Docker is unavailable. The local semantic retriever is the current
  no-Docker fallback.

