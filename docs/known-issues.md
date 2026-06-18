# Known Issues

- Docker is not installed. It is optional because MySQL 8 is installed directly on Windows.
- DeepSeek and MySQL real integrations passed. External service availability and account balance
  remain operational dependencies.
- Stage 2 uses deterministic extraction rules. LLM-based insight extraction and vector search are
  intentionally deferred to later phases.
- Stage 3 includes a Baidu Qianfan AI Search provider. Live search requires a valid
  `BAIDU_QIANFAN_BEARER_TOKEN` in `.env`.
- Qdrant is not installed because Docker is unavailable; local semantic retrieval is used as a
  replaceable fallback.
- v1.4.0 supports assistant-level and expert-level growth, but new Memory remains candidate until
  manually approved. This prevents one-off feedback or low-quality examples from automatically
  changing long-term writing style.
- Article generation creates draft titles and content only. Publishing to 今日头条、百家号、公众号
  remains a manual operation.
- v1.6.0 uses soft deletion for experts and Memory. Deleted items stay in the database for trace
  and rollback safety, but active generation excludes them.
- v1.6.2 extends soft deletion and recycle-bin recovery to assistants and fed writing cases. Restore
  returns items to `disabled`, not `active`, so users must intentionally re-enable anything they want
  to use again.
- v1.6.3 allows permanent deletion only for records with no blocking dependencies. Data that has
  participated in generation, feedback, Memory evidence, or style signals should stay soft-deleted
  to preserve traceability.
- v1.6.4 permits permanent deletion of mistaken Memory records with only their own evidence and
  lifecycle history, but Memory referenced by a generation task trace remains blocked.
- v1.6.5 adds a delivery reset script for clean handoff. For MySQL, the operator must create an
  external backup first because the script intentionally does not store database credentials or run
  `mysqldump` on the user's behalf.
- v1.7.0 supports no-code growth through assistant and expert configuration, fed cases, feedback,
  candidate Memory, and manual approval. It still does not auto-publish, ingest real platform
  performance data, or automatically activate every extracted Memory.
- v1.7.1 can initialize starter assistants and experts for a blank database. These are only starter
  profiles; they still need real case feeding and approved Memory before they become personalized.
- v1.8.0 adds lightweight Memory governance and diversity control, but duplicate and conflict
  detection are still rule-based. It does not replace future vector retrieval, real platform
  performance feedback, or human judgment for high-risk gossip, factual claims, and script spoilers.
- v1.9.0 makes case and feedback training dimension-aware and auditable. Extraction, relevance,
  duplicate detection, and effectiveness recommendations remain deterministic and rule-based;
  users must still review candidate Memory and verify factual, rights, spoiler, and safety risks.
