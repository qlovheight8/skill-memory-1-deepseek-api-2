# Stage 5 Acceptance

## Automated

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m mypy app
.\.venv\Scripts\python.exe -m compileall -q app tests migrations scripts main.py
```

Expected: all commands pass.

## Migration

```powershell
.\.venv\Scripts\python.exe -m alembic current
```

Expected: current revision is `0005 (head)`.

## Delivery Scripts

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start_server.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\backup_mysql.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\restore_mysql.ps1 -BackupFile .\backups\your-backup.sql -Force
.\.venv\Scripts\python.exe .\scripts\final_acceptance.py
```

Expected:

- Startup script upgrades the database and starts FastAPI.
- Backup script writes a timestamped `.sql` file under `backups/`.
- Restore script refuses to run unless `-Force` is provided.
- Final acceptance prints JSON with `"passed": true`.
- Final release version is `1.0.0`.

## Optional Live External Check

```powershell
.\.venv\Scripts\python.exe .\scripts\final_acceptance.py --live-external
```

Expected: DeepSeek and the configured search provider respond successfully. This check may consume
external API quota, so it should not be run repeatedly during normal development.

## Expected Behavior

- The project can be started without remembering raw `uvicorn` or Alembic commands.
- MySQL data can be backed up before risky changes and restored from a selected backup file.
- Delivery acceptance can be rerun by a non-developer and produces a readable pass/fail report.
- `.env`, local virtual environments, SQLite files, scratch work, and backups are not committed.
