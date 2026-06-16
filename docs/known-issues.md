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
