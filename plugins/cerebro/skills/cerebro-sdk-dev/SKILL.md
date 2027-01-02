---
name: cerebro-sdk-dev
description: >-
  Cerebro Platform SDK development harness for Python (`cerebro-sdk`) and
  Node.js/TypeScript (`@cerebro/sdk`). Use when the user wants to install the
  SDKs, write or debug Python/TypeScript analytics scripts, notebooks, ML
  pipelines, or backend integrations using `connect()`, Zero-JSON
  Parquet/Polars/Arrow/Pandas handoff, `source-gateway` API calls,
  `insight-gateway` read-only GraphQL & What-if simulation calls
  (`query_insight` / `queryInsight`), `kit-gateway` inspection/pulling, and
  structured 7-class exception handling. For interactive browser map/chart apps
  (`@cerebro/vis`, `cerebro app`), use `cerebro-app-dev`; for interactive CLI
  data exploration or `cerebro` CLI login/setup, use `cerebro-analyst`.
---

# Cerebro SDK Development Harness

Use this harness when writing Python (`cerebro-sdk`) or Node.js/TypeScript (`@cerebro/sdk`) code backed by Cerebro's persistent local DuckDB worker (`cerebro sdk-serve`). If the user wants an interactive browser map, chart, or domain analytics web application (`@cerebro/vis` + `cerebro app` on `127.0.0.1:43110`), load [cerebro-app-dev](../cerebro-app-dev/SKILL.md).

## 0. Prerequisite Check (CLI & SA Credentials)

Both SDKs spawn the local `cerebro` binary (`resolve_binary`: explicit `binary_path` / `binaryPath` → `CEREBRO_BIN` → `PATH` → `~/.cerebro/bin` → `~/.local/bin`).

1. Check CLI installation, version freshness, and SA authentication first:
   ```bash
   cerebro auth status --format json
   ```
2. If `body.updateAvailable` is present (or `ClientCompatError` `CLIENT_UPGRADE_REQUIRED` occurs), run `cerebro upgrade` first (or `install.sh` / `install.ps1` if on a pre-`0.3.1` binary). If missing or unauthenticated, follow [setup-and-auth.md](../cerebro-analyst/references/setup-and-auth.md) before scaffolding app code.
3. Never hardcode `cgsa_` or `cgao_` tokens in source code; rely on OS Keychain (local) or `CEREBRO_API_KEY` env (containers/CI/headless).

## 1. Load Language Reference on Demand

- **Python (`cerebro-sdk`, Python >= 3.11)**: read [python-sdk.md](references/python-sdk.md)
- **Node.js / TypeScript (`@cerebro/sdk`, Node >= 22)**: read [node-sdk.md](references/node-sdk.md)
- **Exceptions & Recovery Patterns**: read [error-handling.md](references/error-handling.md)

## 2. Architecture Invariants (Always Enforce in Generated Code)

1. **Reuse One Persistent Session per Job/App**:
   - Python: `with connect(...) as session:`
   - Node.js / TypeScript: `const session = await connect(...); try { ... } finally { await session.close(); }` (`await using` requires TypeScript or Node 24+)
   - Never open `connect()` inside tight loops. Reusing the session keeps DuckDB core extensions loaded, 4 MiB cache proxy alive, and R2 STS refreshed in memory.
2. **Use Zero-JSON Parquet Paths for Large Results**:
   - Plain `session.query(sql)` serializes rows via JSON and enforces `default = 1,000` / `max = 10,000` rows.
   - Use `session.query_polars(sql)`, `session.query_arrow(sql)`, `session.query_pandas(sql)`, or `session.query_parquet(sql, path)` in Python, and `await session.queryParquet(sql, path)` in Node/TS.
3. **Inspect Governance Hints & Docs Programmatically**:
   - Read domain docs (`session.read_document` / `readDocument`) and inspect schema (`session.get_table_schema` / `getTableSchema`) before writing analytical SQL.
   - Check `res.unread_docs` (Python property) or `res.unreadDocs()` (TS method) on query results during development so caveats are never missed.
4. **Respect `cerebro.lock` & Spatial Lazy-Loading**:
   - Keep `./cerebro.lock` committed in analytical/ML/app repos (`connect()` honors `"datasets"` snapshots, `"insights"` revisions, and `"kits"` versions/digests by default; pass `lockfile=...` or `no_lock=True` / `noLock: true` explicitly).
   - DuckDB loads `spatial` automatically when SQL uses `ST_*` functions; pass `spatial=True` (`spatial: true`) if pre-loading is required.
5. **Symmetric `source-gateway`, `insight-gateway` & `kit-gateway` Calls**:
   - Data Sources (`source-gateway`, legacy `*service*` methods kept compatible): `list_sources` / `listSources`, `search_sources` / `searchSources`, `get_source_guide` / `getSourceGuide`, `search_endpoints` / `searchEndpoints`, `get_endpoint_schema` / `getEndpointSchema`, `call_source` / `callSource`, `multi_call_sources` / `multiCallSources`.
   - Domain Insights (`Query`-only GraphQL & What-if simulations): `list_insights` / `listInsights`, `get_insight_guide` / `getInsightGuide`, `get_insight_schema` / `getInsightSchema`, `list_insight_revisions` / `listInsightRevisions`, and `query_insight` / `queryInsight` (supports explicit `revision` pinning).
   - Visualization Kits: `list_kits` / `listKits`, `get_kit_guide` / `getKitGuide`, `get_kit_manifest` / `getKitManifest`, and `pull_kits` / `pullKits`.
6. **Catch Structured Exceptions — Not Error Text**:
   - Handle `ValidationError`, `AuthError`, `ScopeError`, `UpstreamError`, `StorageCacheError`, `ClientCompatError`, and `EngineLimitError` cleanly using [error-handling.md](references/error-handling.md).
7. **Report SDK / Engine Bugs & Data Defects with Diagnostic Logs**:
   - When an unexpected `UpstreamError`, `StorageCacheError`, SDK bug, or upstream dataset/insight defect occurs, load [cerebro-issue-reporter](../cerebro-issue-reporter/SKILL.md) and submit via `cerebro issue create --include-cli-logs` (or `session.create_issue(..., include_cli_logs=True)` / `session.createIssue({ ..., includeCliLogs: true })`).
