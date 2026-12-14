# Cerebro Platform Agent Rules

- **Service Account 전용**: CLI·SDK·로컬 MCP는 Service Account 실행 토큰(`cgsa_` · `cgao_`)만 허용한다. 사람 토큰(`cgat_`)·콘솔 토큰(`cgst_`) 사용을 시도하지 말고, 토큰 원문(`cgsa_`·`cgao_`·`cgrt_`)을 출력·커밋하거나 `--api-key <RAW>` 명령 인자로 전달하지 않는다.
- **거버넌스 선행 확인**: 컬럼명·조인 키·시계열(`pitSafe`)·공간 좌표계(`spatialCrs`)를 추측하지 말고 `dataset schema` / `get_table_schema`와 `dataset doc` / `read_document`로 먼저 확인한다.
- **`unreadDocs` 해소 전 결론 금지**: SQL 응답의 `context.datasets.<ds>.unreadDocs`에 미열람 문서가 남아 있으면 반드시 해당 문서를 읽고 질의 가정과 해석을 재검증한 뒤 결론을 보고한다.
- **대용량 결과 stdout 폭발 금지**: 행 수가 많거나 재가공이 필요한 SQL 결과는 stdout JSON 대신 `-o result.parquet` 또는 Python/Node SDK Zero-JSON Parquet(`query_polars`, `query_arrow`, `query_pandas`, `query_parquet`, `queryParquet`) 경로로 저장·적재한다.
- **로컬 우선 · 재현성 유지**: 분석·반복 질의·ML 워크로드는 로컬 DuckDB(`cerebro dataset query`, `cerebro mcp serve`, SDK `connect()`)를 기본으로 사용하고, 프로젝트 분석 코드는 `cerebro.lock` 스냅샷을 존중한다.
