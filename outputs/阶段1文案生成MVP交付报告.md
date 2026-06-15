# 阶段 1 文案生成 MVP 交付报告

> 目标版本：v0.1.0  
> 日期：2026-06-15

## 本阶段完成

- 剧本资料录入与公开、内部、剧透三级资料管理。
- 情感、恐怖、欢乐、推理机制和通用五类配置化专家。
- 专家自动路由和用户指定专家能力。
- 抖音文案 Skill。
- 通用写作 Agent。
- 基础防剧透和夸张表达审核。
- 三个候选文案生成、审核状态和生成链路保存。
- 人工好评、差评、原因标签和修改后文案保存。
- FastAPI 剧本、资料、生成和反馈接口。
- `0002` 可升级、可回滚数据库迁移。
- 无 Docker 的 MySQL 安全初始化脚本。

## 自动化验收

```text
pytest：19 passed
Ruff：All checks passed
MyPy：Success: no issues found in 42 source files
PowerShell MySQL 初始化脚本：语法通过
```

测试覆盖：

- 五类专家路由。
- 用户指定专家。
- 写作上下文只包含公开资料。
- 剧透资料命中后阻止文案通过。
- 禁止夸张表达审核。
- 三个候选版本生成和持久化。
- 模型失败时任务标记失败。
- 人工反馈保存。
- 完整 API 流程。
- 数据库迁移升级和回滚。

## 外部联调状态

### MySQL

MySQL 8 已安装并运行：

```text
服务名：MySQL260615
端口：3306
```

创建项目数据库需要 MySQL root 密码。请在项目根目录运行：

```powershell
.\scripts\setup_mysql.ps1
.\.venv\Scripts\python.exe -m alembic upgrade head
```

脚本会安全提示输入 root 密码和新的 `script_user` 密码，并自动更新 `.env`。

### DeepSeek

API Key 已正确放入 `.env`，请求能够到达 DeepSeek 官方接口。当前响应为：

```text
HTTP 402 Payment Required
```

需要为 DeepSeek 账户充值后才能完成真实文案生成验收。模拟模型回归测试已全部通过。

## 人工验收

充值并完成 MySQL 初始化后：

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.api.main:app --reload
```

访问 `http://127.0.0.1:8000/docs`，依次：

1. 创建《童话镇》剧本，标签填写“情感”。
2. 添加一条公开资料和一条剧透资料。
3. 调用生成接口，确认选择情感专家并返回三个版本。
4. 确认候选文案未直接包含剧透资料。
5. 为其中一个版本提交好评或差评。

## 当前限制

- 阶段 1 只支持抖音 Skill。
- 防剧透当前使用确定性规则，后续阶段会增强语义审核。
- 尚未实现案例投喂、品牌主编和长期 Memory。
- DeepSeek 余额不足时真实生成接口返回 502，不会伪造成功结果。

## 数据库回滚

```powershell
.\.venv\Scripts\python.exe -m alembic downgrade 0001
```

该操作会删除阶段 1 业务表。正式环境执行前必须备份。

