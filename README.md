# Script Copywriter

剧本杀店铺个性化文案智能体。当前版本为阶段 1 文案生成 MVP。

## Requirements

- Python 3.12+
- MySQL 8（生产环境；本地可先使用 SQLite）
- Git
- Docker（可选，用于启动 MySQL）

## Quick Start

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
Copy-Item .env.example .env
alembic upgrade head
uvicorn app.api.main:app --reload
```

访问 `http://127.0.0.1:8000/health/live` 验证服务。

## Test

```powershell
python -m pytest
python -m ruff check .
python -m mypy app
```

## Configuration

配置全部通过环境变量或 `.env` 提供。真实 `.env` 不得提交到 Git。

阶段 0 不要求真实 DeepSeek Key；测试使用模拟传输，不产生 API 费用。

## Configure Existing MySQL Without Docker

MySQL 已安装时，在项目根目录运行：

```powershell
.\scripts\setup_mysql.ps1
.\.venv\Scripts\python.exe -m alembic upgrade head
```

脚本会在本机安全提示输入 MySQL root 密码和新的项目账户密码，并自动更新 `.env`。
不要将密码发送到聊天或写入 `.env.example`。
