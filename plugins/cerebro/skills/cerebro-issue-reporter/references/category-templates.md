# Issue Category Schemas & 2,000-Char Description Templates

All issues share universal constraints enforced by `issue-gateway`:

- `title`: `5..120` chars, single line (`\n` forbidden).
- `description`: `20..2000` chars after trim. Use concise Markdown sections (`## 현상 / 요청`, `## 분석 맥락 및 영향`, `## 확인한 가이드·전제`) and keep raw SQL/GraphQL inside `spec`.
- Attachments: `<= 10 MiB` each, max `5` per create/comment (`image/png`, `image/jpeg`, `image/webp`, `image/gif`, `application/pdf`, `application/json`, `application/x-ndjson`, `text/plain`).
- Zero-Secret: Any raw `cgsa_` / `cgao_` / `cgrt_` / `cgat_` / `cgst_` token, `Bearer` header, STS secret, or PEM block triggers `400 SECRET_DETECTED_IN_PAYLOAD`.

---

## 1. `dataset_request` — 신규 데이터셋 추가 요청

### `spec` JSON Schema

```json
{
  "domain": "real_estate",
  "proposedDatasetHint": "molit_building_energy",
  "desiredGrainAndKeys": "법정동코드(bjd_code, 10자리) + 건축물대장 PK × 월(ym)",
  "analyticalUseCase": "노후 단지 리모델링·재건축 에너지 효율 비용 대비 매매가 할인율 추정에서 건물 에너지 등급 변수가 부재함",
  "candidateSources": [
    "https://www.data.go.kr/ (국토교통부 녹색건축인증·에너지효율등급 공개 원천)"
  ]
}
```

- Required: `domain`, `desiredGrainAndKeys`, `analyticalUseCase`
- Optional: `proposedDatasetHint`, `candidateSources` (up to 5 strings)

---

## 2. `dataset_defect` — 데이터셋 내 오류 리포트

### `spec` JSON Schema

```json
{
  "dataset": "apt_trade",
  "table": "apt_trade.trades",
  "snapshotId": "42",
  "defectType": "pit_leakage",
  "reproSql": "SELECT count(*) AS future_rows FROM apt_trade.trades WHERE contract_date > published_at",
  "expectedVsActual": "contract_date <= published_at 불변식 기준 0건 기대 대비 128건 관측",
  "sampleRowCount": 128
}
```

- Required:
  - `dataset`: dataset slug
  - `table`: `<dataset>.<table>`
  - `defectType`: `missing_data` | `value_anomaly` | `duplicate` | `pit_leakage` | `join_key_mismatch` | `unit_or_crs` | `schema_mismatch` | `other`
  - `reproSql`: single read-only `SELECT` query (`<= 2000` chars)
  - `expectedVsActual`: concise comparison with units and counts
- Optional: `snapshotId` (always include when `cerebro.lock` or `snapshots` is available), `sampleRowCount`

---

## 3. `insight_defect` — Insights 내 오류

### `spec` JSON Schema

```json
{
  "insightId": "estate-valuation",
  "revision": "rev-20261229-01",
  "defectType": "what_if_anomaly",
  "targetEntityKey": "complex_id=1168010100-0012",
  "reproGraphql": "query { valuation(complexId: \"1168010100-0012\", jeonseRatioShockBps: 500) { fairPriceKrw riskScore } }",
  "expectedVsActual": "전세가율 +500bps 충격 시 역전세 위험 점수 단조 증가 기대 대비 음수(-0.42) 반환"
}
```

- Required:
  - `insightId`: insight ID from `cerebro insight list`
  - `revision`: exact `x-cerebro-revision` header or `cerebro.lock` revision
  - `defectType`: `estimation_anomaly` | `what_if_anomaly` | `schema_or_unit` | `upstream_snapshot_drift` | `execution_error` | `other`
  - `reproGraphql`: read-only GraphQL query (and variables) (`<= 2000` chars)
  - `expectedVsActual`: expected domain/schema behavior vs. observed output
- Optional: `targetEntityKey`

---

## 4. `guide_doc` — 가이드 문서 오류 및 보강

### `spec` JSON Schema

```json
{
  "targetKind": "dataset_doc",
  "targetId": "real_estate/apt_trade",
  "issueKind": "missing_caveat",
  "quotedExcerpt": "price_krw 컬럼은 거래 금액을 나타낸다.",
  "suggestedCorrection": "직거래(deal_type='direct') 포함 여부와 특수관계인 저가 거래 필터링 권장 조건을 주의사항 절에 명시 필요"
}
```

- Required:
  - `targetKind`: `dataset_doc` | `service_guide` | `insight_guide` | `platform_guide`
  - `targetId`: document ID, service ID, or insight ID
  - `issueKind`: `factual_error` | `missing_caveat` | `ambiguous_definition` | `broken_example`
  - `suggestedCorrection`: proposed correction or empirical caveat to add
- Optional: `quotedExcerpt` (`<= 500` chars)

---

## 5. `service_issue` — 외부 데이터 원천(`source-gateway` / `service-gateway`) 연동 추가 및 오류

### `spec` JSON Schema

```json
{
  "subKind": "endpoint_defect",
  "service": "molit-real-estate",
  "endpointId": "getAptRentTransactions",
  "providerDocUrl": "https://www.data.go.kr/",
  "reproParamsSummary": "lawdCd=11680, dealYmd=202611 호출 시 XML 페이지네이션 2페이지 누락",
  "requestIds": ["req_01941b2c3d4e"]
}
```

- Required:
  - `subKind`: `new_service_request` | `new_endpoint_request` | `endpoint_defect` | `schema_mismatch`
  - `service`: existing service ID (or proposed slug for `new_service_request`)
- Optional: `endpointId`, `providerDocUrl`, `reproParamsSummary`, `requestIds` (pair with `--include-cli-logs` on `5xx`/proxy errors)

---

## 6. `client_tooling` — CLI · SDK · MCP 도구 오류 및 개선 요청

### `spec` JSON Schema

```json
{
  "component": "local_duckdb",
  "subKind": "bug",
  "clientVersion": "0.4.0",
  "osArch": "macos-aarch64",
  "errorCode": "STORAGE_CACHE_ERROR",
  "reproSteps": "cerebro dataset pull apt_trade --pin 실행 중 네트워크 재연결 후 index.sqlite WAL 잠금 경합 발생"
}
```

- Required:
  - `component`: `cli` | `local_duckdb` | `mcp_local` | `mcp_remote` | `python_sdk` | `ts_sdk` | `lockfile`
  - `subKind`: `bug` | `improvement`
  - `reproSteps`: minimal command or SDK snippet (`<= 2000` chars)
- Optional: `clientVersion`, `osArch`, `errorCode`, `requestIds`
- **Rule**: Whenever `subKind` is `bug`, pass **`--include-cli-logs`** on `cerebro issue create` (or `include_cli_logs=True` / `includeCliLogs: true` in Python/TS SDK and local MCP) so `cerebro-cli-diagnostics.json` is attached automatically.

---

## Recommended `description` Markdown Template (`<= 2,000` chars)

```markdown
## 현상 / 요청 요약
- 대상: `<dataset / insight / service / guide / cli>`
- 핵심 내용: 한두 문장으로 무엇이 잘못되었거나 왜 필요한지 요약.

## 분석 맥락 및 영향
- 수행 중이던 검증/분석 목적과 이 문제로 인해 막히거나 왜곡되는 지표·판단을 기술.

## 사전 확인 사항
- 열람한 가이드 문서 ID 및 `cerebro.lock` 스냅샷·리비전 기준을 명시.
- 첨부 파일(분포 차트 이미지 또는 `--include-cli-logs` 진단 번들) 설명.
```
