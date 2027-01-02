---
name: cerebro-issue-reporter
description: >-
  Cerebro Platform structured issue reporting, local CLI diagnostic log
  bundling, and feedback lifecycle tracking harness (`cerebro issue`). Use when
  an agent or user discovers a dataset defect (missing partitions, anomalies,
  duplicates, PIT leakage, join key or unit/CRS mismatches), needs a new dataset
  or external API service integration, finds an `insight-gateway` model or
  What-if simulation error, spots missing or inaccurate guide documentation,
  encounters a `cerebro` CLI / local DuckDB / SDK / MCP bug, or wants to check
  status (`issued` -> `checked` -> `progressing` -> `completed` / `rejected`)
  and reply on previously reported issues. For data exploration and SQL/GraphQL
  analysis use `cerebro-analyst`; for SDK application scaffolding use
  `cerebro-sdk-dev`.
---

# Cerebro Issue Reporter Harness

Turn analytical anomalies, missing datasets, insight model errors, documentation gaps, and client tooling failures into structured, reproducible feedback tracked end-to-end on Cerebro Platform (`ISS-<number>`).

## 0. Mandatory 4-Step Verification Before Reporting

Never file speculative or unverified reports. Complete these four checks first:

1. **Verify Domain Guides & Unread Docs First**:
   - Read every `unreadDocs` entry (`cerebro dataset doc <id>`), `cerebro insight guide <id>`, or `cerebro source guide <id>` for the target resource.
   - If the behavior is a documented domain rule (e.g., cancelled trades, disclosure lag) rather than a data bug, do **not** report `dataset_defect`. If the guide omitted or ambiguously stated a caveat you had to discover empirically, report under **`guide_doc`**.
2. **Pin Exact Reproducibility Coordinates**:
   - Record exact identifiers: `dataset` + `table` + `snapshotId` (from `cerebro.lock` or `cerebro dataset snapshots`), `insightId` + immutable `revision` (`x-cerebro-revision`), `source` (`service`) + `endpointId`, or `cerebro --version` + OS/arch.
   - Reduce SQL, GraphQL, or CLI reproduction to a minimal, self-contained read-only snippet showing **Expected vs. Actual**.
3. **Attach Visual Evidence & Local CLI Diagnostic Logs Without Context Bloat**:
   - Pass charts, screenshots, or PDFs via `--attach <path>` (`<= 10 MiB` per file, max `5` files; allowed: `PNG`, `JPEG`, `WEBP`, `GIF`, `PDF`, and UTF-8 `.json`/`.jsonl`/`.log`). Never paste base64 binaries into chat or descriptions.
   - **Mandatory for `client_tooling` and any gateway `5xx` / connection / ShareLease / DuckDB / SDK error**: pass **`--include-cli-logs`** (optional `--log-lines 200`, max `1000`). The CLI packages `~/.cerebro/logs/cli.jsonl` (already secret-redacted and `~`-normalized) together with an offline `doctor` health snapshot, `cerebro.lock` summary, and recent `x-request-id` headers into `cerebro-cli-diagnostics.json` automatically.
   - To inspect what local logs exist before sending:
     ```bash
     cerebro issue logs --lines 100 --errors-only
     ```
4. **Enforce Strict Formatting & Zero-Secret Rules**:
   - **`title`**: `5..120` chars, single line, format `[<target>] <concise symptom or request>`.
   - **`description`**: **`20..2000` chars maximum** (server rejects `> 2000` chars with `400 DESCRIPTION_TOO_LONG`). Keep prose dense and structured; put SQL/GraphQL/repro steps in `--spec` and plots/logs in `--attach` / `--include-cli-logs`.
   - **Zero-Secret**: Never include raw tokens (`cgsa_`, `cgao_`, `cgrt_`, `cgat_`, `cgst_`), `Bearer` headers, or private keys anywhere in `title`, `description`, `spec`, or comments (server rejects with `400 SECRET_DETECTED_IN_PAYLOAD`).

## 1. Choose One of the 6 Issue Categories

Read [category-templates.md](references/category-templates.md) for exact `--spec` fields and ready-to-run templates.

| Category | When to Use | Required `spec` Fields |
|---|---|---|
| `dataset_request` | Needed analytical data does not exist in `cerebro dataset list` | `domain`, `desiredGrainAndKeys`, `analyticalUseCase` |
| `dataset_defect` | Missing rows, value anomaly, duplicates, PIT leakage, join key or unit/CRS error in an existing table | `dataset`, `table`, `defectType`, `reproSql`, `expectedVsActual` *(+ `snapshotId` strongly recommended)* |
| `insight_defect` | Estimation anomaly, What-if invariant violation, SDL/unit mismatch, or execution error in `insight-gateway` | `insightId`, `revision`, `defectType`, `reproGraphql`, `expectedVsActual` |
| `guide_doc` | Factual error, missing caveat, ambiguous metric definition, or broken example in a dataset/source/insight/platform guide | `targetKind`, `targetId`, `issueKind`, `suggestedCorrection` |
| `service_issue` | Request a new external Data Source/endpoint in `source-gateway` (`service-gateway`), or report endpoint proxy/OpenAPI schema defects | `subKind`, `service` *(+ `endpointId`, `providerDocUrl`, `requestIds` as applicable)* |
| `client_tooling` | Bug or UX friction in `cerebro` CLI, local DuckDB offload, `cerebro.lock`, MCP, `cerebro-sdk`, or `@cerebro/sdk` | `component`, `subKind`, `reproSteps` *(always pair with `--include-cli-logs` on bugs)* |

## 2. Submit an Issue (CLI First)

Prefer the `cerebro issue` CLI whenever shell access is available *(fall back to MCP `create_issue` with `include_cli_logs: true` only in shell-restricted IDE hosts)*:

```bash
# 1) Inspect live category rules & limits if unsure
cerebro issue categories --format json

# 2) Submit a dataset defect with a chart attachment
cerebro issue create \
  --category dataset_defect \
  --title "[apt_trade.trades] 2024-03 해제 거래 미분리 의심" \
  --description-file ./issue-body.md \
  --spec '{"dataset":"apt_trade","table":"apt_trade.trades","snapshotId":"42","defectType":"value_anomaly","reproSql":"SELECT ym, count(*) FROM apt_trade.trades WHERE ym = '\''2024-03'\'' GROUP BY 1","expectedVsActual":"해제 건 제외 시 3,120건 기대 대비 3,490건 관측"}' \
  --attach ./anomaly-chart.png \
  --format json

# 3) Submit a local CLI / DuckDB / SDK error with automatic diagnostic log bundle
cerebro issue create \
  --category client_tooling \
  --title "[local_duckdb] spatial ST_Intersects 실행 시 확장 로드 실패" \
  --description-file ./cli-bug.md \
  --spec '{"component":"local_duckdb","subKind":"bug","reproSteps":"cerebro dataset query --datasets geo_boundary --sql \"SELECT ST_Point(127.0, 37.5)\""}' \
  --include-cli-logs \
  --log-lines 200 \
  --format json
```

Record the returned issue key (e.g., `ISS-42`) in your analysis notes or report handoff so the user and future sessions can track resolution.

## 3. Track Status Lifecycle & Continue the Conversation

Every reported issue follows a 5-state lifecycle scoped to your Service Account's owner (`owner_id`):

- `issued`: Submitted and queued for operating agent triage.
- `checked`: Triaged and reproduced/classified by Cerebro operating agents.
- `progressing`: Fix, data backfill, model revision, or documentation update in progress.
- `completed`: Resolved — inspect `resolutionNote` for the fixed snapshot ID, insight revision, doc path, or CLI version (run `cerebro upgrade` or `cerebro dataset lock --upgrade`).
- `rejected`: Declined (e.g., violates platform read-only/`Query`-only/privacy principles, upstream license constraint, or non-reproducible) — inspect `resolutionNote` for the explanation and recommended alternative.

```bash
# List issues under the same Account owner (--mine filters to current SA only)
cerebro issue list --format json
cerebro issue list --status completed,rejected --mine --format json

# Inspect full status timeline, operator replies, and resolutionNote
cerebro issue get ISS-42 --format json

# Reply to an operator question or provide additional evidence / logs
cerebro issue comment ISS-42 \
  --body "요청하신 2024-04 구간 교차 집계 결과와 재실행 CLI 진단 로그를 첨부합니다." \
  --attach ./april-check.png \
  --include-cli-logs \
  --format json
```
