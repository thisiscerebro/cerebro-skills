# Execution Modes: CLI vs Local MCP vs SDK vs `--remote`

Cerebro Platform separates **Control Plane & Governance** (`api.cerebro.crafthomelab.com`, 15-minute scoped R2 STS) from **SQL Compute** (local DuckDB `v2.0.1` + 4 MiB loopback cache proxy). Choose the entry point that best fits the task:

| Mode | Command / Entry | Where Compute Runs | Best Used For | Key Limits / Notes |
|---|---|---|---|---|
| **Local CLI** | `cerebro dataset query` | Client DuckDB (`~/.cerebro/cache`) | Shell exploration, repeatable scripts, exporting `-o out.parquet` | Starts DuckDB per command; non-TTY pipes emit 5-field JSON automatically |
| **Local MCP** | `cerebro mcp serve` | Client DuckDB (persistent stdio server) | Claude Code, Codex, Antigravity, Cursor interactive SQL & catalog tools | Exposes 6 local dataset tools (`list_datasets`, `read_document`, `find_tables`, `get_table_schema`, `list_snapshots`, `query`); keeps extension load & STS in memory |
| **Python / TS SDK** | `cerebro-sdk` / `@cerebro/sdk` | Client DuckDB + gateway RPC via `cerebro sdk-serve` | Multi-query analysis, DataFrames/Arrow, `service` & `insight` calls, ML/apps | Single persistent worker; Zero-JSON Parquet handoff (`query_polars`, `query_arrow`, `query_pandas`, `queryParquet`) + `call_service` / `query_insight` |
| **Domain Insights & Services** | `cerebro insight ...` / `cerebro service ...` | Server Knative revisions (`insight-gateway`) / upstream proxy (`service-gateway`) | Read-only (`Query`-only) valuation/attribution models, What-if simulations, live APIs | Online only; 3-tier revision pinning (`-r <rev>` → `cerebro.lock` → `defaultRevision`) |
| **Remote SQL Fallback** | `cerebro dataset query --remote` (or `/mcp` HTTP) | Server `query-runner` (homelab k8s) | Quick single lightweight checks without local cache warm-up | Strict `2560Mi` OOM limit & timeout; switch to local mode on `EngineLimitError` (Exit `8`) |

## Bundled Local MCP Tools (`cerebro mcp serve`)

When this plugin is enabled, the bundled `cerebro` stdio MCP server provides the 6 local DuckDB dataset tools:
- `list_datasets`: Catalog listing + `documents[]` guides
- `read_document`: Full domain guide / methodology / recipe text (`<domain>/<slug>`)
- `find_tables`: Search tables by dataset, domain, key kind/scheme, `epistemic`, `pitSafe`, `spatialRole`, or keyword
- `get_table_schema`: Columns, types, PIT metadata, spatial CRS, and provenance
- `list_snapshots`: Available snapshot IDs & timestamps
- `query`: Read-only DuckDB SQL executed locally (use `--remote` only when explicitly launching `cerebro mcp serve --remote`)

*(Note: External API proxy calls and read-only domain insights run online against `service-gateway` / `insight-gateway` — invoke them via CLI `cerebro service ...` / `cerebro insight ...`, Python/Node SDK `session.call_service` / `session.query_insight`, or Cerebro's remote `/mcp` endpoint. In cloud-hosted Remote Agent VMs such as Antigravity Remote Agents where the off-VM host does not attach local `stdio` MCP servers into `<mcp_servers>`, call the pre-installed `cerebro` CLI (`cerebro dataset list|doc|tables|schema|snapshots|query`) or `cerebro-sdk` / `@cerebro/sdk` directly — they execute against the exact same local DuckDB engine, R2 STS cache, and governance contracts.)*

### Pinning Scope in Local MCP or CLI

- Limit attached domains per command or session with `--domains <domain1,domain2>` (applied as `X-Cerebro-Domains` intersection).
- Restrict DuckDB memory or runtime cleanly with `--memory-limit 2GB --timeout-secs 120`.
- Remember: MCP `query` returns inline JSON rows. Whenever a query might return large tables, run CLI `cerebro dataset query -o ./result.parquet` or use the SDK Zero-JSON Parquet methods instead.
