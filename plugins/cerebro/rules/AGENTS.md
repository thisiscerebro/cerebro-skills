# Cerebro Platform Agent Rules

- **Service Account 전용**: CLI·SDK·로컬 MCP는 Service Account 실행 토큰(`cgsa_` · `cgao_`)만 허용한다. 사람 토큰(`cgat_`)·콘솔 토큰(`cgst_`) 사용을 시도하지 말고, 토큰 원문(`cgsa_`·`cgao_`·`cgrt_`)을 출력·커밋하거나 `--api-key <RAW>` 명령 인자로 전달하지 않는다.
- **CLI · SDK 우선, MCP 호출 최소화**: 쉘·스크립트 실행이 가능한 에이전트 환경에서는 컨텍스트 점유를 줄이고 전 기능(`dataset`·`service`·`insight`·`lock`·`-o`)을 일관되게 다루기 위해 **`cerebro` CLI(`--format json`, `-o result.parquet`)와 Python/Node SDK(`connect()`)를 기본 1순위**로 사용한다. 번들된 로컬 MCP(`cerebro mcp serve`)는 쉘 실행이 제한된 IDE 채팅 전용 호스트 등 호환·보조 경로로만 최소 사용하고, 원격 `/mcp`(`--remote`)는 비상 폴백용으로만 둔다.
- **거버넌스·가이드 선행 확인**: SQL 작성 전 `cerebro dataset schema`와 `cerebro dataset doc`(쉘 미지원 호스트는 MCP `get_table_schema`·`read_document`)으로 컬럼·조인 키·시계열(`pitSafe`)·공간 좌표계(`spatialCrs`)를 확인하고, 도메인 인사이트(`insight-gateway`) 호출 전에도 반드시 `cerebro insight guide`와 `cerebro insight schema --field ...`로 GraphQL 필드·단위·결측(`null`을 `0`으로 대체 금지) 규칙을 먼저 확인한다.
- **`unreadDocs` 해소 전 결론 금지**: SQL 응답의 `context.datasets.<ds>.unreadDocs`에 미열람 문서가 남아 있으면 반드시 해당 문서를 읽고 질의 가정과 해석을 재검증한 뒤 결론을 보고한다.
- **대용량 결과 stdout 폭발 금지**: 행 수가 많거나 재가공이 필요한 SQL 결과는 stdout/MCP 인라인 JSON 대신 `cerebro dataset query -o result.parquet` 또는 Python/Node SDK Zero-JSON Parquet(`query_polars`, `query_arrow`, `query_pandas`, `query_parquet`, `queryParquet`) 경로로 저장·적재한다.
- **로컬 우선 · 리비전 재현성 유지**: 분석·반복 SQL·ML 워크로드는 로컬 DuckDB(`cerebro dataset query`, SDK `connect()`)를 기본으로 사용하고, 프로젝트 분석에서는 `cerebro.lock`의 데이터셋 스냅샷(`[datasets]`)과 인사이트 불변 리비전(`[insights]` 또는 `-r <revision>`)을 고정·기록한다.
