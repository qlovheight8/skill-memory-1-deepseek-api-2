# Delivery Guide

This guide is the handoff checklist for running the script-copywriter project on a Windows machine.

## 1. Required Software

- Python 3.12
- Git
- MySQL Community Server 8
- MySQL command-line tools: `mysql.exe` and `mysqldump.exe`

Docker is optional. This project currently supports direct MySQL installation on Windows.

## 2. Configure `.env`

Copy `.env.example` to `.env`, then fill these values:

```dotenv
DATABASE_URL=mysql+pymysql://script_user:your-password@127.0.0.1:3306/script_copywriter?charset=utf8mb4
APP_API_KEY=your-local-or-production-api-key
DEEPSEEK_API_KEY=your-deepseek-key
WEB_SEARCH_PROVIDER=baidu_qianfan
BAIDU_QIANFAN_BEARER_TOKEN=your-baidu-qianfan-token
```

For local personal use, `APP_API_KEY` may stay empty. Before exposing the service to a LAN, public
network, or production environment, set a strong `APP_API_KEY` and send it as `X-API-Key` when
calling business APIs. Health endpoints remain public for deployment checks.

Never commit `.env`. It contains real credentials and is ignored by Git.

## 3. Initialize MySQL

If the database user has not been created yet:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\setup_mysql.ps1
```

The script asks for the MySQL root password and a project database password, then updates
`DATABASE_URL` in `.env`.

## 4. Install Dependencies

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

## 5. Start The Service

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start_server.ps1
```

The script runs database migrations first, then starts FastAPI.

Open:

- API docs: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/health/live`

Useful options:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start_server.ps1 -Reload
powershell -ExecutionPolicy Bypass -File .\scripts\start_server.ps1 -Port 8010
powershell -ExecutionPolicy Bypass -File .\scripts\start_server.ps1 -SkipMigration
```

## 6. Backup Data

Run this before upgrades, experiments, or delivery handoff:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\backup_mysql.ps1
```

Backups are written to `backups/` and ignored by Git.

## 7. Restore Data

Restores are destructive. Confirm the selected file first:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\restore_mysql.ps1 -BackupFile .\backups\script_copywriter-20260101-120000.sql -Force
```

## 8. Final Acceptance

Run local checks without consuming external API quota:

```powershell
.\.venv\Scripts\python.exe .\scripts\final_acceptance.py
```

Run live external checks only when needed:

```powershell
.\.venv\Scripts\python.exe .\scripts\final_acceptance.py --live-external
```

## 9. Git Release Checklist

Before handing off a version:

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m mypy app
.\.venv\Scripts\python.exe -m alembic current
```

Expected current migration for `v1.0.0`: `0005 (head)`.

## 10. Operational Notes

- Candidate memories do not affect generation until approved.
- Feedback creates style signals, which help track whether experts are improving.
- Search results from Baidu Qianfan are stored and traced when generation uses web search.
- Rotate any API key that was pasted into chat or shared outside the machine.
- Use `APP_API_KEY` before exposing the service outside your own computer.
