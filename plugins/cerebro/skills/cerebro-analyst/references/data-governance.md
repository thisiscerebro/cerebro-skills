# Data Governance, Reproducibility & Cache Management

## 1. Read Domain Docs Before Interpreting Results

Datasets include Context Hub guides (`documents[]`: guides, dataset notes, methodologies, recipes). Avoid dumping full `sources[]` payloads into context during initial exploration—filter by `--domain` / `--keyword`, use `--format table` (or `--compact --format json` when programmatic parsing is needed), and check `--all` / `--offset 50` plus `--tier all` (for Silver datasets):

```bash
cerebro dataset list --domain <domain> --format table
cerebro dataset list --keyword <kw> --format table
cerebro dataset list --all --compact --format json   # Only when JSON fields (provides/documents[]) are needed
cerebro dataset list --tier all --format table       # Include Silver-tier datasets (default tier=gold)
cerebro dataset doc <domain>/<slug> --format markdown
```

When executing SQL (`cerebro dataset query` or SDK `session.query`), JSON responses return `body.context.datasets.<ds>.unreadDocs`. If `unreadDocs` is non-empty:
1. Read every listed document immediately via `cerebro dataset doc <doc_id> --format markdown` *(or MCP `read_document` only in shell-restricted hosts)*.
2. Re-check filters, aggregations, exclusions, or caveats against those docs before presenting findings.

## 2. Schema, PIT Safety & Spatial CRS Contracts

Never assume column types, nullable semantics, join keys, or coordinate systems. Inspect every target table first (`dataset tables` defaults to `limit=20`; pass `--datasets <ds>` or `--all` to avoid truncation):

```bash
cerebro dataset tables --datasets <ds> --format json
cerebro dataset schema <ds>.<table> --format json
```

Key governance hints to verify:
- **Join keys (`keyKind`, `keyScheme`)**: Align administrative codes, entity IDs, or temporal grains before joining tables.
- **`epistemic` & `pitSafe` / `pitRole` / `pitCoverageFrom`**: Point-in-time safety indicates whether rows reflect historical knowledge as-of event time vs retroactively revised records. Check `pitCoverageFrom` before running backtests or longitudinal comparisons.
- **`spatialCrs` / `spatialRole`**: Geospatial tables on Cerebro typically use Korean projected CRS (`EPSG:5179`) or documented WGS84 geometries. Load DuckDB `spatial` automatically when SQL uses `ST_*` functions (or explicitly pass `--spatial`). Convert units/projections explicitly when mixing CRS.

## 3. Reproducibility with `cerebro.lock`

Pin exact dataset snapshots (`[datasets]`) and domain insight revisions (`[insights]`) in `cerebro.lock` at your project root so repeated runs and teammates see identical data and model revisions:

```bash
# Dataset snapshots ([datasets])
cerebro dataset snapshots <ds>           # List available snapshot versions & timestamps
cerebro dataset lock <ds>                # Safe merge: keeps existing pins, adds <ds> at latest
cerebro dataset lock --snapshot <ds>=12  # Pin specific snapshot version
cerebro dataset lock --as-of 2026-12-01T00:00:00Z
cerebro dataset lock --upgrade [<ds>...] # Explicitly advance existing pins to latest
cerebro dataset lock --check             # Detect drift against server latest (Exit 2 LOCK_DRIFT)
cerebro dataset lock --remove <ds>

# Domain insight revisions ([insights])
cerebro insight revisions <id>                  # List defaultRevision + pinned historical revisions
cerebro insight lock <id>                       # Safe merge: pins <id> at current defaultRevision
cerebro insight lock --revision <id>=<revision> # Pin an explicit historical revision
cerebro insight lock --upgrade [<id>...]        # Advance locked insights to latest defaultRevision
cerebro insight lock --check                    # Detect drift against server defaultRevision
cerebro insight lock --remove <id>
```

- CLI (`dataset query`, `dataset pull`, `insight query`) and SDK (`connect()`, `query_insight` / `queryInsight`) honor `./cerebro.lock` automatically (override path with `--lock <path>` or bypass with `--no-lock`). Explicit `-r / --revision <rev>` on `insight query` takes precedence over `cerebro.lock`.
- Expired dataset snapshots (`365+` days after retention cleanup when not locally cached) or retired insight revisions fail strictly (`SNAPSHOT_EXPIRED` / `REVISION_NOT_FOUND`, Exit `4`) instead of silently falling back to latest.

## 4. Offline Bundles (`pull`) & Package-Manager Cache

`~/.cerebro/cache/` stores DuckLake SQLite metadata (`meta/<ds>/s<id>.sqlite`, `context.json`) and 4 MiB-aligned Parquet chunks (`blobs/`) plus a SQLite WAL index (`index.sqlite`).

- **No silent auto-eviction**: Cached datasets never disappear on TTL or LRU.
- **Pre-loading**:
  ```bash
  cerebro dataset pull <ds1> <ds2> --pin       # Warm meta + chunks and pin snapshots
  cerebro dataset pull --all --meta-only       # Download only metadata + docs for offline browsing
  cerebro --offline dataset query --datasets <ds> --sql "SELECT ..."
  ```
- **Soft Warning & Explicit Pruning**:
  - Exceeding `warn_cache_bytes` (default `20 GiB`) or `< 5 GiB` free disk emits a single warning line on `stderr`.
  - Inspect & clean explicitly:
    ```bash
    cerebro cache status
    cerebro cache pin <ds>@<snapshot_id> --note "baseline-study"
    cerebro cache unpin <ds>@<snapshot_id>
    cerebro cache prune --older-than 30d --revoked --dry-run
    cerebro cache prune --older-than 30d --revoked
    ```
  - Active running sessions (`active_sessions` PIDs in `index.sqlite`) and pinned snapshots are protected during `prune`.
