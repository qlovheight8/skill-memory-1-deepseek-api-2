# Known Issues

- Docker is not installed. It is optional because MySQL 8 is installed directly on Windows.
- DeepSeek and MySQL real integrations passed. External service availability and account balance
  remain operational dependencies.
- Stage 2 uses deterministic extraction rules. LLM-based insight extraction and vector search are
  intentionally deferred to later phases.
- Stage 3 provides the search provider interface and a fixture provider. A real external search API
  key/provider is still needed for live internet search.
- Qdrant is not installed because Docker is unavailable; local semantic retrieval is used as a
  replaceable fallback.
