# Changelog

## v1.9.0 - Feeding Calibration And Controlled Growth

- Split each fed case into independently reviewable candidate memories for title, opening,
  structure, tone, turning point, CTA, and risk dimensions.
- Added case learning focus, human review notes, and source rights status through reversible
  migration `0010`.
- Changed feedback learning so empty one-click praise creates no Memory, bad feedback without an
  edit creates avoidance rules only, and edited drafts can create multiple dimension candidates.
- Added balanced no-vector Memory selection with a six-item limit, prompt character budget,
  dimension quotas, quality and evidence ranking, recent-use penalties, and strict assistant and
  expert isolation.
- Added generation strategy cards and trace fields for `memory_plan`, `memory_dimensions`, and
  `avoided_recent_strategies`.
- Added Memory effectiveness metrics, dimension coverage, low-effect detection, and training
  recommendations to the assistant training panel.
- Added prompt-injection and unknown-rights warnings to Memory governance.
- Added regression coverage for multidimensional feeding, feedback calibration, strategy rotation,
  effectiveness reporting, injection detection, and migration rollback.

## v1.8.0 - Memory Governance And Diversity Control

- Added a Memory governance service and `/api/v1/admin/memories/governance` so candidate
  memories show quality scores, duplicate warnings, conflict warnings, suggested actions, and
  impact previews before manual approval.
- Added `POST /api/v1/memories/{memory_id}/review` for approve, reject, disable, archive,
  delete, restore, edit-and-approve, and merge review actions while keeping Memory lifecycle
  events auditable.
- Added diversity fingerprints and recent-pattern avoidance to assistant-based article generation
  using existing generation task traces, without adding a database migration.
- Extended the assistant training panel with diversity observations for repeated title patterns,
  opening patterns, and structure signatures.
- Added platform and expert-type normalization metadata so Chinese labels such as 抖音 and 恐怖
  remain user-friendly while analytics keep a stable internal label.
- Added regression coverage for Memory governance, edit approval, diversity trace persistence,
  and Chinese label normalization.

## v1.7.1 - Default Workspace Bootstrap

- Added an idempotent default workspace bootstrap for a clean database with no assistants.
- The bootstrap creates a 今日头条八卦文章助手 and a 剧本杀文案助手 with four starter writing
  experts, but does not create cases, memories, or generated test content.
- Added `POST /api/v1/assistants/bootstrap-defaults`, a command-line bootstrap script, and a
  minimal testing-console button on the assistant management page.
- Added regression coverage to ensure repeated bootstrap calls do not duplicate assistants or
  experts.

## v1.7.0 - No-Code Assistant Training

- Added assistant training summaries under `/api/v1/admin/assistants/{assistant_id}/training`
  so each assistant can show cases, Memory counts, recent generations, Memory usage, and a
  readiness score.
- Improved case extraction into multi-dimension candidate Memory covering title patterns, opening
  hooks, structure, tone, turning points, CTA style, and risks while using assistant and expert
  profiles from database configuration.
- Improved feedback-derived candidate Memory so assistant and expert profiles are included in the
  extracted preference and additional business-specific feedback tags are recognized.
- Improved active Memory retrieval order by expert scope, topic or content relevance, confidence,
  evidence count, and recency while preserving assistant and expert isolation.
- Added a minimal UI training panel and regression coverage for no-code third-assistant training.

## v1.6.5 - Delivery Database Reset

- Added a guarded delivery reset script for preparing a clean customer database while preserving
  schema, migrations, code, and environment configuration.
- The reset supports dry-run counts, explicit confirmation, SQLite auto-backup, MySQL backup
  acknowledgement, ordered dependency-safe deletion, and identity counter reset.
- Added delivery reset documentation and regression coverage for clearing all business data.

## v1.6.4 - Memory Permanent Cleanup

- Allowed permanent deletion of soft-deleted Memory records when the only dependencies are their
  own Memory evidence and lifecycle event records.
- Memory evidence and event rows are now deleted together with the Memory and recorded in cleanup
  audit metadata.
- Added trace-based protection so a Memory referenced by generation task `memory_ids` still cannot
  be permanently deleted.
- Added regression coverage for both clean Memory cleanup and used-Memory deletion blocking.

## v1.6.3 - Permanent Delete Guardrails

- Added cleanup audit logs so permanent deletion records minimum trace metadata without preserving
  full deleted content.
- Added permanent-delete preview and execution APIs for assistants, experts, cases, and memories.
- Permanent deletion now requires the explicit confirmation phrase `永久删除`.
- Permanent deletion is blocked when dependent records exist, including generation tasks, style
  signals, cases, memories, case insights, or memory evidence.
- Added recycle-bin UI actions for dependency preview and guarded permanent deletion.
- Added regression coverage for clean permanent deletion, blocked dependency deletion, confirmation
  validation, and audit log creation.

## v1.6.2 - Cleanup Filters And Recycle Bin

- Added `status` lifecycle support for fed writing cases with migration `0008`, enabling active,
  disabled, archived, and deleted case states.
- Added assistant lifecycle endpoints for disable, archive, soft delete, and restore.
- Added case lifecycle endpoints for disable, archive, soft delete, and restore; inactive cases can
  no longer be extracted into new candidate memories.
- Added list filtering for assistants, experts, cases, and recycle-bin data so normal management
  pages can stay focused on active or disabled items.
- Added a testing-console recycle bin for archived and deleted assistants, experts, cases, and
  memories, with restore actions that bring items back as disabled.
- Added regression coverage for assistant and case cleanup lifecycle behavior and the recycle-bin UI.

## v1.6.1 - Article Output Parsing Resilience

- Fixed assistant-based content generation failing with `Article writer returned invalid structured
  output` when the LLM returned fenced JSON, Chinese field names, or simple title/body text instead
  of strict raw JSON.
- Added regression coverage for Markdown-style and fenced JSON article outputs.

## v1.6.0 - Memory And Expert Governance

- Added assistant and expert active-status enforcement before generation, so disabled, archived,
  or deleted writing assets cannot be used accidentally.
- Added expert soft-delete lifecycle endpoints for disable, archive, delete, and restore.
- Added Memory archive, soft-delete, and restore endpoints, and extended the testing console with
  Memory lifecycle controls.
- Added exact Memory de-duplication that merges repeated insights into an existing Memory and
  increases its evidence count instead of creating unbounded duplicates.
- Unified script-kill copywriting into the assistant-based generation path by supporting
  `source_type=script` on article generation, using database assistants and experts instead of the
  old standalone expert branch.
- Renamed the testing console generation entry to "助手统一生成" and changed the old script page into
  a script material library only.
- Added regression coverage for inactive asset blocking, assistant-based script copywriting,
  Memory de-duplication, soft deletion, and the updated UI.

## v1.5.1 - Web Search Failure Rollback Fix

- Fixed article generation returning Internal Server Error when web search was enabled and search
  result persistence failed after a database flush.
- Added rollback handling so generation can continue with local Memory and user input while
  returning a warning to the testing console.
- Added workflow and API regression tests for poisoned search results.

## v1.5.0 - Testing Console Usability

- Rebuilt the minimal testing console into separate `/ui/...` subpages for settings, dashboard,
  assistants, experts, cases, articles, scripts, feedback, and memories.
- Added required-field markers, client-side validation, submit-in-progress states, and success or
  failure messages for key actions.
- Added active Memory management views so approved memories can be reviewed separately from
  candidate, rejected, and disabled memories.
- Added article generation trace display for assistant, expert, content, task, Memory IDs, search
  result IDs, and warnings.
- Improved DeepSeek error messages for invalid keys, quota or balance issues, timeouts, network
  failures, and invalid model responses.
- Added warnings when web search fails so the UI can clearly show that generation continued with
  local context only.

## v1.4.1 - Feedback Memory Extraction Fix

- Improved feedback-derived Memory extraction so candidates are based on reason tags, comments,
  edited content keywords, structure signals, and length changes instead of mostly defaulting to
  "shorter and more restrained".
- Made feedback Memory confidence vary by evidence strength while still keeping single-feedback
  memories as candidates that require manual approval.
- Added unit coverage for specific feedback tags, comments, and bad-feedback confidence behavior.

## v1.4.0 - Layered Assistant And Expert Growth

- Added expert-scoped case feeding so examples can train either an assistant or a specific expert.
- Added expert-scoped Memory retrieval for generation: assistant-level active memories are shared
  under the assistant, while expert-level memories stay isolated to that expert.
- Added feedback-derived expert candidate memories and expert-linked style signals for generated
  articles.
- Rebuilt the minimal `/ui` dashboard for assistant creation, expert creation, case feeding,
  article generation, feedback, and Memory review.
- Added migration `0007` for layered growth columns and nullable non-script generation tasks.

## v1.3.0 - Database Experts And Article Generation

- Added database-backed writing experts under `/api/v1/experts`.
- Added general article generation under `/api/v1/articles/generate`, using assistant, expert,
  topic, word count, optional requirements, optional web search, active Memory, and generation trace.
- Added persisted article generation tasks with `content_type=article` and no required script row.
- Added integration coverage for article generation, expert isolation, case feeding, and feedback
  growth.

## v1.2.0 - Multi Assistant Spaces

- Added configurable writing assistants for platform-specific workspaces.
- Added assistant-scoped case feeding, memory extraction, active memory retrieval, generation
  traces, feedback memories, and style signals.
- Added assistant management API under `/api/v1/assistants`.
- Extended the minimal `/ui` dashboard with assistant creation and assistant-scoped case feeding.
- Added migration `0006` for assistant spaces and isolation columns.

## v1.1.0 - Minimal Human Testing UI

- Added a lightweight `/ui` browser dashboard for human testing.
- The UI supports script creation, material feeding, copy generation, feedback submission, memory
  review, dashboard stats, and expert inspection.
- The UI automatically sends `X-API-Key` from browser local storage when configured.
- Added integration coverage to confirm the testing UI is available.

## v1.0.0 - Final Hardened MVP Release

- Added optional `X-API-Key` protection for business and admin APIs.
- Made production mode fail closed when API key protection is required but not configured.
- Kept health endpoints public for deployment liveness and readiness checks.
- Updated final acceptance to work with configured API keys.
- Added security coverage for local development, configured API keys, and production fail-closed
  behavior.

## v0.5.0 - Delivery Operations Package

- Added Windows one-command startup script with optional migration and reload flags.
- Added MySQL backup and restore scripts that read connection details from `.env`.
- Added final acceptance script for delivery checks, with optional live external API validation.
- Added delivery guide and stage 5 acceptance documentation.
- Ignored local database backup output under `backups/`.

## v0.4.0 - Operations Feedback Loop

- Added style signal tracking so every good, bad, or neutral content feedback can be tied back to
  the selected writing expert.
- Added admin dashboard APIs for operational counts, feedback distribution, memory status, and
  expert signal summaries.
- Added bulk memory transition APIs so candidate memories can be approved, rejected, disabled, or
  deprecated without one-by-one calls.
- Added expert listing and routing preview APIs to make expert expansion easier to verify.
- Added migration `0005` for the stage 4 feedback loop table.

## v0.3.2 - Baidu Qianfan Live Search Validation

- Adjusted Qianfan `resource_type_filter` handling after live API validation.
- Confirmed live Baidu Qianfan search returns results and persists them to MySQL.
- Ignored local `work/` diagnostic scripts so secrets and scratch files are not committed.

## v0.3.1 - Baidu Qianfan Search Provider

- Added Baidu Qianfan AI Search provider for `POST /v2/ai_search/web_search`.
- Added `.env` configuration placeholders for Qianfan Bearer Token, endpoint, search source, and resource type.
- Added flexible response parsing for Qianfan search result shapes.
- Kept secrets out of code and Git-tracked examples.

## v0.3.0 - Stage 3 Search and Retrieval

- Added configurable web search provider interface.
- Added persisted search results with source URL, confidence, verification, and conflict status.
- Added generation source tracing for search results used during copywriting.
- Added local semantic retrieval document index as the no-Docker fallback for Qdrant.
- Added search and similarity API routes.
- Added generation workflow search behavior when local public material is missing and search is allowed.
- Verified stage 3 migrations on real MySQL with downgrade and re-upgrade.

## v0.2.0 - Stage 2 Case Feeding and Controlled Growth

- Added writing case ingestion APIs.
- Added deterministic case insight extraction.
- Added candidate Memory generation with evidence records.
- Added Memory approval, rejection, disable, and listing APIs.
- Added active Memory retrieval into the copywriting workflow.
- Added feedback edit-difference analysis that creates candidate store preference Memory.
- Verified stage 2 migrations on real MySQL with downgrade and re-upgrade.

## v0.1.0 - Stage 1 Copywriting MVP

- Added script and spoiler-classified material management.
- Added configurable emotion, horror, comedy, reasoning, and general experts.
- Added deterministic expert routing and Douyin copywriting skill.
- Added writer and basic spoiler/content review agents.
- Added generation trace records and human feedback storage.
- Added stage 1 API routes, database migration, and regression tests.
- Verified real DeepSeek generation and MySQL persistence.

## v0.0.1 - Stage 0 Engineering Baseline

- Added FastAPI application and live/readiness health checks.
- Added environment-based configuration with secret-safe representation.
- Added SQLAlchemy database layer and first reversible Alembic migration.
- Added a unified DeepSeek gateway with mocked tests.
- Added structured JSON logging.
- Added test, lint, type-check, Docker Compose, and developer documentation baselines.
