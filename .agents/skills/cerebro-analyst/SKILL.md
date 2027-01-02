---
name: cerebro-analyst
description: >-
  Cerebro Platform CLI-first data exploration, domain insight, and analysis
  harness. Use when the user asks to discover available datasets, external data
  sources (`source-gateway`), or domain insights (`insight-gateway`), query or
  analyze data on Cerebro via the `cerebro` CLI (with local DuckDB MCP kept only
  as a compatibility fallback for shell-restricted hosts), run interpretable
  GraphQL model queries or What-if simulations (`cerebro insight`), verify data
  governance (domain docs, PIT safety, spatial CRS, snapshots, immutable
  revisions, `cerebro.lock`), or set up and authenticate the `cerebro` CLI
  (`install`, `login`, `doctor`). Routes specialized domain analysis to
  installed `cerebro-domain-*` skills, interactive map/chart/dashboard web app
  building (`cerebro kit`, `cerebro app`, `@cerebro/vis`) to `cerebro-app-dev`,
  Python/Node application development to `cerebro-sdk-dev`, and structured
  platform bug/data/insight feedback reporting to `cerebro-issue-reporter`.
---

# Cerebro Analyst Harness

Use this CLI-first harness to discover live data, APIs & domain insights, enforce Cerebro data governance, and run reproducible local DuckDB analyses and read-only GraphQL model queries without bloating agent context or overloading the server.

## 0. Preflight (Environment, Auto-Upgrade & Auth Check)

Always verify CLI availability, version freshness, and Service Account (SA) authentication before exploring or querying:

```bash
cerebro auth status --format json
```

- **Missing CLI**: Follow [setup-and-auth.md](references/setup-and-auth.md) to install via `install.sh` (macOS/Linux) or `install.ps1` (Windows) and run `cerebro doctor`.
- **Automatic Upgrade on Drift**:
  - If `body.updateAvailable` is present in `cerebro auth status --format json`, immediately run `cerebro upgrade --format json` so both the local `cerebro` CLI binary (SHA-256 verified) and installed agent plugins (`claude-code` / `antigravity`) stay current before starting analysis.
  - If `body.cliVersion` is absent (pre-`0.3.1` binary without `cerebro upgrade`), bootstrap once via `curl -fsSL https://resources.cerebro.crafthomelab.com/cli/install.sh | sh` (or `install.ps1` on Windows) so future updates use `cerebro upgrade`.
- **Unauthenticated SA**: If `authenticated` is `false` (or `service-required` / `UNAUTHENTICATED` occurs), guide the user to log in with a **Service Account** (`cerebro login` interactively, or `CEREBRO_API_KEY` env / `cerebro login --api-key-stdin` in headless sessions). Never accept `cgat_` user tokens or `cgst_` console tokens.

## 1. Live Capability Discovery ("What Can I Do?")

Do **not** guess or hardcode available datasets, data sources, insights, or visualization kits, and **avoid dumping `cerebro guide --with-datasets --format json` or unfiltered `cerebro dataset list --format json` (~260+ KB) straight into context**. Query lean summaries scoped to the active SA (`(SA policy ∩ owner policy) ∩ X-Cerebro-Domains`):

```bash
cerebro guide --format markdown
cerebro dataset list --format table        # Default tier=gold (pass --tier all to include silver; if total > 50, pass --all or --offset 50)
cerebro source list --format table         # Permitted external Data Sources (legacy alias: `cerebro service list`; pass --all or --keyword <kw>)
cerebro insight list --format table        # If total > 50, pass --all (or filter via --domain / --keyword)
cerebro kit list --format table            # Permitted map/chart/reference visualization kits (pass --all if total > 50)
```

*(When programmatic JSON is needed, filter first with `--domain <domain>` / `--keyword <kw>` / `--compact`, or pipe through `jq` so full `sources[]` arrays do not flood or truncate stdout.)*

Summarize for the user:
1. Permitted datasets grouped by domain/tier (`gold` / `silver`), including their `documents[]` guides (check `total` vs `limit` so page 2+ items are never missed).
2. Permitted external Data Sources (`source-gateway`, legacy alias `service-gateway`).
3. Permitted read-only domain insights & What-if simulation models (`insight-gateway`, including `defaultRevision` and `requires`).
4. Permitted Visualization Kits (`kit-gateway`, e.g., `kakao-maps`, `naver-maps`, `google-maps`, `maplibre-deckgl`, `tradingview-lightweight`, `kr-spatial-boundaries`).
5. Whether local DuckDB cache is warm (`cachedDatasets`) or lockfile (`cerebro.lock`) is active.

## 2. Harness Routing (CLI & SDK First, MCP Minimized)

Pick the execution path that matches the user's goal:

- **Default Execution (`cerebro` CLI First)**: Whenever shell execution is available (Claude Code, Codex, Antigravity local & remote), **prefer `cerebro` CLI commands (`--format table` for human/compact discovery, `--format json` + `jq` for structured fields, `-o ./out.parquet` for data) over MCP tools**. CLI calls keep context lean, write large outputs directly to files, and cover `dataset`, `source` (`service` alias), `insight`, `kit`, `app`, `issue`, `lock`, `cache`, and `upgrade` symmetrically.
- **Interactive Map, Chart & Domain Analytics Web Apps (`cerebro app` + `@cerebro/vis`)**: Load [cerebro-app-dev](../cerebro-app-dev/SKILL.md) whenever the user wants an interactive browser dashboard, map analytics app (Kakao/Naver/Google Maps, MapLibre + Deck.gl), TradingView time-series chart, What-if simulation UI, or customizable app with local user state on `http://127.0.0.1:43110`.
- **Python or Node.js/TypeScript Coding**: Load [cerebro-sdk-dev](../cerebro-sdk-dev/SKILL.md) whenever the user wants multi-query analysis scripts, notebooks, DataFrame/Arrow pipelines, ML workloads, or backend apps using `connect()`.
- **Specialized Domain Analysis**: If an installed `cerebro-domain-*` skill matches the user's target domain (e.g., domain-specific methodology, schema conventions, PIT caveats), load that skill alongside this harness before writing SQL or GraphQL.
- **Platform Feedback & Defect Reporting (`cerebro issue`)**: When you uncover a dataset quality defect, missing dataset/source need, `insight-gateway` model anomaly, guide documentation gap, or CLI/DuckDB error — or need to check status/reply on a prior `ISS-<number>` — load [cerebro-issue-reporter](../cerebro-issue-reporter/SKILL.md).
- **Compatibility Fallback (Local MCP vs `--remote`)**: Check [local-vs-remote.md](references/local-vs-remote.md). Use bundled local MCP (`cerebro mcp serve`) **only** in shell-restricted IDE chat hosts where CLI execution is unavailable; avoid `--remote` (`2560Mi` OOM cap) except for emergency lightweight fallback checks.

## 3. 6-Step Governed Analysis Loop

Follow these steps in order via the `cerebro` CLI before drawing any analytical conclusion *(fall back to the matching local MCP dataset tool only when shell execution is unavailable)*:

1. **Read Dataset Docs First** (never assume metric meanings or exclusions; do not re-run unfiltered `dataset list` if already inspected):
   - Narrow search if needed: `cerebro dataset list --domain <domain> --format table` (or `--keyword <kw>`, `--tier all` for Silver)
   - Read guide in lean Markdown: `cerebro dataset doc <domain>/<slug> --format markdown`
2. **Inspect Table Schema & Contracts** (always pass dot-qualified `<ds>.<table>`; verify join keys, `epistemic`, `pitSafe`, `spatialCrs`):
   - `cerebro dataset tables --dataset <ds> --format table` *(note: unfiltered `dataset tables` defaults to `limit=20`; pass `--all` or `--limit 50` when scanning wide domains)*
   - `cerebro dataset schema <ds>.<table> --format json`
3. **Lock Reproducibility** (dataset snapshots + insight revisions in `cerebro.lock`):
   - Datasets: `cerebro dataset snapshots <ds>` → `cerebro dataset lock <ds>` (`--upgrade` to advance, `--check` to detect drift)
   - Insights: `cerebro insight revisions <id>` → `cerebro insight lock <id>` (or `--revision <id>=<rev>`)
   - Optional pre-warming: `cerebro dataset pull <ds> --pin` (for fast repeat or `--offline` SQL analysis)
4. **Execute Locally & Audit Governance Hints**:
   - Small exploratory SQL (always qualify `<ds>.<table>`; `cerebro >= 0.4.0` auto-infers `<ds>` from `<ds>.<table>`, while `--datasets <ds>` stays supported):
     `cerebro dataset query --datasets <ds> --sql "SELECT ... FROM <ds>.<table> LIMIT 50" --format json`
   - Large result sets: **always export directly to file** (`-o result.parquet`, `.csv`, or `.jsonl`) instead of stdout/MCP JSON so row payloads do not flood agent context:
     ```bash
     cerebro dataset query --datasets <ds> -o ./out.parquet --sql "SELECT ... FROM <ds>.<table>"
     ```
   - Inspect `body.context.datasets.<ds>.unreadDocs` in JSON output. If non-empty, read every listed document (`cerebro dataset doc <doc_id> --format markdown`) before trusting or finalizing conclusions. See [data-governance.md](references/data-governance.md).
5. **Combine External Data Sources (`source-gateway`) When Needed**:
   - Discover & call read-only endpoints in order: `source list [--all|--keyword <kw>]` → `source endpoints --source <src> [--all|--keyword <kw>]` → `source guide <src>` → `source schema <src>.<op>` → `source call` / `source multi-call` *(legacy `cerebro service ...` stays supported as a compatible alias; if semantic `source search` returns `EMBEDDING_UNAVAILABLE`, use `source list` / `source endpoints` without positional query)*. See [service-gateway.md](references/service-gateway.md).
6. **Query Interpretable Domain Insights & What-if Simulations (`insight-gateway`)**:
   - Discover & execute read-only (`Query`-only) GraphQL models in order: `insight list [--all]` → `insight guide <id>` → `insight schema <id> --field <rootField>` *(always slice with `--field`/`--type` first instead of dumping full 50+ KB SDL)* → `insight revisions <id>` / `insight lock <id>` → `insight query <id> [-r <revision>]`. Never impute `null` domain caveats as `0`. See [insight-gateway.md](references/insight-gateway.md).

## 4. Security & Error Contract

- **Secrets**: Never pass raw keys on argv (`--api-key`), never print/log `cgsa_`·`cgao_`·`cgrt_` values, and never store tokens in git.
- **5-Field JSON Envelope & Exit Codes**: Non-TTY pipes emit `{ok, status, headers, body, error}` automatically (`0` ok, `2` `ValidationError`, `3` `AuthError`, `4` `ScopeError`, `5` `UpstreamError`, `6` `StorageCacheError`, `7` `ClientCompatError`, `8` `EngineLimitError`). Follow `error.hint` when recovering.
- **Local Diagnostic Log Triage**: On unexpected gateway `5xx`, lease/cache, or DuckDB failures, inspect recent redacted CLI failures with `cerebro issue logs --errors-only --lines 50` (and attach `--include-cli-logs` via `cerebro-issue-reporter` when reporting).
- **Persistent Cache Hygiene**: `~/.cerebro/cache/` never evicts cached Parquet chunks automatically. Run `cerebro cache status` or `cerebro cache prune --older-than 30d --revoked --dry-run` when warned (`>= 20 GiB` cache or `< 5 GiB` free disk).
