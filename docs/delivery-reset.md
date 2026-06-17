# Delivery Reset Guide

Use this guide before handing the project to a new user or customer.

The reset keeps code, migrations, `.env` settings, and database schema. It deletes business data:

- assistants and writing experts
- fed cases, case insights, memories, memory evidence, and memory events
- scripts and script materials
- generated tasks, generated content, feedback, style signals, and generation sources
- search and retrieval cache data
- cleanup audit logs and system events

It does not delete files in Git and does not change API keys.

## 1. Preview Data To Be Deleted

From the project root:

```powershell
.\.venv\Scripts\python.exe scripts\delivery_reset.py
```

This is a dry run. It only prints counts.

## 2. Back Up First

SQLite databases are copied automatically into `backups/` when execution starts.

For MySQL, create a backup yourself before executing. Example:

```powershell
mysqldump -u script_user -p script_copywriter > backup-before-delivery.sql
```

## 3. Execute Reset

For SQLite:

```powershell
.\.venv\Scripts\python.exe scripts\delivery_reset.py --execute --confirm RESET_DELIVERY_DATA
```

For MySQL:

```powershell
.\.venv\Scripts\python.exe scripts\delivery_reset.py --execute --confirm RESET_DELIVERY_DATA --i-have-backed-up
```

The confirmation phrase is intentionally long so the reset cannot happen by accident.

## 4. Verify Clean System

Run:

```powershell
.\.venv\Scripts\python.exe scripts\delivery_reset.py
.\.venv\Scripts\python.exe scripts\final_acceptance.py
```

All listed business tables should show `0`. The app should still pass final acceptance.

