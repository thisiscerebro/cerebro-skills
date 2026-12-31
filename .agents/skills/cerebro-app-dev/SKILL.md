---
name: cerebro-app-dev
description: >-
  Interactive spatial, map, chart, and domain analytics web application builder
  harness for Cerebro Platform (`cerebro kit`, `cerebro app`, `@cerebro/vis`).
  Use whenever the user wants to build, customize, or run a browser-based
  dashboard, map analytics app (Kakao Maps, Naver Maps, Google Maps, MapLibre +
  Deck.gl), financial/macro/real-estate charting app (TradingView Lightweight or
  Advanced Charts), What-if simulation UI (`insight-gateway`), or personal
  watchlist/portfolio app combining read-only Cerebro DuckLake tables with
  writable local user state on `http://127.0.0.1:43110`.
---

# Cerebro Interactive Analytics App Harness (`cerebro-app-dev`)

Build customizable, local-first React + TypeScript + Vite + `@cerebro/vis` analytics web applications powered by Cerebro's governed local DuckDB BFF (`127.0.0.1:43110`), read-only GraphQL domain insights, and Visualization Kits (`kit-gateway`).

## 0. Preflight & Security Invariants

1. **Verify CLI (>= `0.3.1`) & Service Account Auth**:
   ```bash
   cerebro auth status --format json
   ```
   - If `body.updateAvailable` is set, run `cerebro upgrade` first. If unauthenticated, follow [setup-and-auth.md](../cerebro-analyst/references/setup-and-auth.md) (`cerebro login` or `CEREBRO_API_KEY`).
   - Node.js `>= 22` is required (`server/bff.mjs` uses built-in `node:http` and `node:sqlite`).
2. **Strict Browser Trust Boundary (Zero-Secret in Browser)**:
   - **Never** expose `cgsa_`, `cgao_`, `cgrt_`, or R2 STS credentials to frontend code, `VITE_*` env vars, `localStorage`, or URL query strings.
   - The browser talks **only** to same-origin `/__cerebro/*` on `http://127.0.0.1:43110` with the per-run `X-Cerebro-App-Token` CSRF header (`createAppClient()` handles this automatically).
   - Keep fixed port **`43110`** (`http://127.0.0.1:43110` / `http://localhost:43110`) during development so platform-issued commercial map JS keys pass browser `Origin`/`Referer` allowlists.

## 1. 7-Step Governed App-Building Loop

Execute these steps in order before writing UI components:

1. **Discover & Read Governance Guides First** (never guess schemas, CRS, or kit capabilities):
   ```bash
   cerebro dataset list --domain <domain> --format table
   cerebro dataset doc <domain>/<slug> --format markdown
   cerebro dataset schema <ds>.<table> --format json
   cerebro insight list --format table        # Pass --all if total > 50
   cerebro insight guide <insight_id>
   cerebro insight schema <insight_id> --field <rootField>
   cerebro kit list --format table            # Pass --all if total > 50
   cerebro kit guide <kit_id> --format markdown
   cerebro kit manifest <kit_id> --format json
   ```
2. **Lock Reproducible Snapshots, Revisions & Kits in `cerebro.lock`**:
   ```bash
   mkdir -p my-analytics-app && cd my-analytics-app
   cerebro dataset lock <ds1>,<ds2>
   cerebro insight lock <insight_id>
   cerebro kit pull <kit1>,<kit2> --lock
   ```
   - `cerebro kit pull --lock` verifies SHA-256 digests (`~/.cerebro/cache/kits/<id>/<version>/`, including short-lived R2 STS SigV4 download for `licensed_bundle` kits) and pins `"kits"` alongside `"datasets"` and `"insights"` in `./cerebro.lock`.
3. **Scaffold the Local App Workspace (`cerebro app init`)**:
   ```bash
   cerebro app init . --name my-analytics-app --kits kakao-maps,tradingview-lightweight
   pnpm install   # or: npm install --allow-remote=all
   ```
   Generated workspace layout:
   - `cerebro.lock` — pinned dataset snapshots, insight revisions, and kit versions/SHA-256.
   - `server/bff.mjs` — zero-dependency Node `>= 22` local BFF (`127.0.0.1:43110`) enforcing `Host` DNS-rebinding protection, `X-Cerebro-App-Token` CSRF, read-only DuckDB SQL (`/__cerebro/query`, `/__cerebro/geojson`), GraphQL insight proxy (`/__cerebro/insight`), read-only service calls (`/__cerebro/service/call`), kit bootstrap + `.env` BYOK (`/__cerebro/kits/:id/bootstrap` with `Cache-Control: no-store`), and writable `.cerebro/local_user.sqlite` (`/__cerebro/user-state/:ns[/:key]`).
   - `src/` — customizable React + TypeScript + Vite + Tailwind frontend importing `@cerebro/vis`.
   - `.env.example` — optional BYOK (`CEREBRO_KIT_<ID>_KEY`) template for self-deployment.
4. **Implement Domain Spatial & Map Views**:
   - Load [spatial-and-maps.md](references/spatial-and-maps.md) for the 4 map engines (`kakao-maps`, `naver-maps`, `google-maps`, `maplibre-deckgl`), DuckDB `EPSG:5179 -> EPSG:4326` (`always_xy := true`) SQL + viewport BBox parameterized queries, `partitionSpatialRows` (`NULL` coordinate protection), `attachDeckOverlay` WebGL layers, and the `rawMap` vendor-native escape hatch.
5. **Implement Time-Series Charts, What-if Insights & Writable User State**:
   - Load [charts-and-user-state.md](references/charts-and-user-state.md) for TradingView (`buildTimeSeriesWithGaps`, `EPISTEMIC_SERIES_STYLES`, `buildConfidenceBandSeries`, `buildPolicyRegimeBands`, `createCerebroDatafeed`), interactive `insight-gateway` What-if controls, and `.cerebro/local_user.sqlite` persistence (watchlists, custom polygon tags, notes, parameter presets).
6. **Render the Governance & Provenance Bar**:
   - Every Cerebro analytics app **must** call `client.getGovernance()` + `evaluateGovernanceStatus(summary, queryContext)` from `@cerebro/vis` and display pinned dataset snapshots, insight revisions, kit versions, and any `unreadDocs` warnings (without inline `style` attributes). If `unreadDocs` appears during testing, read those docs via `cerebro dataset doc` and verify your app's metric labels/filters.
7. **Run, Verify & Customize (`cerebro app dev` / `cerebro app start`)**:
   ```bash
   # Live HMR development (Vite proxied behind BFF on http://127.0.0.1:43110)
   cerebro app dev

   # Production bundle build + local BFF serving dist/ on http://127.0.0.1:43110
   pnpm run build
   cerebro app start
   ```

## 2. Selecting the Right Visualization Kits

| Kit ID | Kind | Best For |
|---|---|---|
| `kakao-maps` | `external_sdk` | Korean street/parcel tiles, complex boundaries, Roadview (`rawMap`), Korean POI context |
| `naver-maps` | `external_sdk` | Korean cadastral (`CadastralLayer`), Panorama street view, crisp domestic typography |
| `google-maps` | `external_sdk` | Global coverage, 3D photorealistic tiles, Street View |
| `maplibre-deckgl` | `static_bundle` | 100k+ WebGL scatter/polygon/3D hexagon layers at 60 fps (`attachDeckOverlay`), offline/open tiles |
| `tradingview-lightweight` | `static_bundle` | Fast financial/real-estate price & volume series, `NULL` whitespace gaps, confidence bands |
| `tradingview-advanced` | `licensed_bundle` | Multi-pane technical studies & symbol comparison via `createCerebroDatafeed` (requires `kit` entitlement) |
| `kr-spatial-boundaries` | `reference_asset` | Canonical `EPSG:4326` Korean administrative boundary PMTiles & offline Pretendard CJK glyphs |

## 3. Non-Negotiable Data & Epistemic Guardrails in UI Code

- **Coordinate Order & CRS**: Transform projected Korean geometries (`EPSG:5179`, `EPSG:5174`, `EPSG:5186`) inside DuckDB SQL using `ST_Transform(geom, 'EPSG:5179', 'EPSG:4326', always_xy := true)` so `ST_X` is always longitude (`[-180, 180]`) and `ST_Y` is always latitude (`[-90, 90]`). Pass `[lon, lat]` to `@cerebro/vis` (`toProviderPoint` converts to `(lat, lng)` for Kakao/Naver/Google automatically).
- **Never Coerce `NULL` to `0` or `(0, 0)`**:
  - Spatial rows with `NULL` or invalid coordinates must be separated via `partitionSpatialRows(rows, extractor)` and surfaced in a "Missing coordinates (`N` rows)" badge/drawer — never plotted at `(0, 0)`.
  - Time-series periods with `NULL` values (e.g., months with zero apartment trades) must be emitted as TradingView Whitespace `{ time }` via `buildTimeSeriesWithGaps` — never plotted as `0`.
- **Visual Epistemic Distinction**: Style `observed_fact` series as solid lines and `synthetic_estimate` / model predictions as dashed lines with uncertainty bands (`EPISTEMIC_SERIES_STYLES`, `buildConfidenceBandSeries`).
- **BYOK Self-Hosting**: When a user wants to deploy the app outside `127.0.0.1:43110` (or use their own vendor quota), instruct them to copy `.env.example` to `.env` (gitignored) and set `CEREBRO_KIT_<UPPER_SNAKE_ID>_KEY` (e.g. `CEREBRO_KIT_KAKAO_MAPS_KEY`). `server/bff.mjs` automatically prioritizes `.env` BYOK over `kit-gateway` bootstrap.
