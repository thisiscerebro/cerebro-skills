# Execution Modes: CLI & SDK First vs Compatibility MCP & `--remote`

Cerebro Platform separates **Control Plane & Governance** (`api.cerebro.crafthomelab.com`, 15-minute scoped R2 STS) from **SQL Compute** (local DuckDB `v2.0.1` + 4 MiB loopback cache proxy). Follow the **CLI/SDK-first** priority order below to keep agent context lean and maintain full feature symmetry:

| Priority / Mode | Command / Entry | Where Compute Runs | Best Used For | Key Limits / Notes |
|---|---|---|---|---|
| **1. Local CLI (Default)** | `cerebro dataset\|service\|insight ...` | Client DuckDB (`~/.cerebro/cache`) + online gateways | Shell exploration, catalog/schema inspection, `-o out.parquet`, `cerebro.lock`, `service` & `insight` queries | Non-TTY pipes emit 5-field JSON automatically; zero inline row bloat when using `-o` or `jq` |
| **1. Python / TS SDK (Default for Code)** | `cerebro-sdk` / `@cerebro/sdk` | Client DuckDB + gateway RPC via `cerebro sdk-serve` | Multi-query analysis, DataFrames/Arrow, `service` & `insight` calls, notebooks, ML/apps | Single persistent worker; Zero-JSON Parquet handoff (`query_polars`, `query_arrow`, `query_pandas`, `queryParquet`) + `call_service` / `query_insight` |
| **2. Local MCP (Compatibility Fallback)** | `cerebro mcp serve` | Client DuckDB (persistent stdio server) | **Shell-restricted IDE chat hosts** where CLI/bash execution is unavailable | Exposes only 6 dataset tools (`list_datasets`, `read_document`, `find_tables`, `get_table_schema`, `list_snapshots`, `query`); returns inline JSON into context |
| **3. Remote SQL Fallback** | `cerebro dataset query --remote` (or `/mcp` HTTP) | Server `query-runner` (homelab k8s) | Emergency single lightweight check without local cache warm-up | Strict `2560Mi` OOM limit & timeout; switch to local CLI/SDK on `EngineLimitError` (Exit `8`) |

## Why CLI & SDK Take Priority Over MCP

1. **Context Efficiency**: MCP `tools/call` injects full JSON payloads directly into conversation context. With the `cerebro` CLI or SDK, you can export directly to disk (`-o ./result.parquet`), slice GraphQL schemas (`cerebro insight schema <id> --field ...`), or pipe JSON envelopes through shell/Python filters.
2. **Full Capability Symmetry**: Local `cerebro mcp serve` covers only 6 dataset tools, whereas the `cerebro` CLI and SDKs cover `dataset`, `service`, `insight`, `lock`, `cache`, `auth`, and `upgrade` uniformly.
3. **Identical Local & Remote Agent Execution**: Both local terminals and cloud-hosted Remote Agent VMs (such as Antigravity Remote Agents, where off-VM hosts do not attach local `stdio` MCP servers into `<mcp_servers>`) run the exact same `cerebro` CLI and SDK commands against local DuckDB and R2 STS cache.

## Bundled Local MCP Tools (Compatibility / Shell-Less Fallback Only)

`.mcp.json` and `mcp_config.json` remain bundled for backward compatibility and shell-restricted hosts (`list_datasets`, `read_document`, `find_tables`, `get_table_schema`, `list_snapshots`, `query`). When shell access is available, prefer the equivalent `cerebro dataset list|doc|tables|schema|snapshots|query` CLI commands instead of calling MCP tools.

### Pinning Scope & Resource Caps

- Limit attached domains per command or session with `--domains <domain1,domain2>` (applied as `X-Cerebro-Domains` intersection).
- Restrict local DuckDB memory or runtime cleanly with `--memory-limit 2GB --timeout-secs 120`.
- Whenever a query might return large tables, always use CLI `cerebro dataset query -o ./result.parquet` or SDK Zero-JSON Parquet methods.
