# Cerebro Skills — Agent Analysis Harness

[Cerebro Platform](https://cerebro.crafthomelab.com) 데이터를 로컬 DuckDB(`v2.0.1`) · `cerebro mcp serve` · Python(`cerebro-sdk`) / TypeScript(`@cerebro/sdk`) SDK로 탐색하고 분석하기 위한 **Claude Code · OpenAI Codex · Google Antigravity** 호환 플러그인 및 분석 하네스 저장소다.

## 1. 플러그인 · 스킬 설치

GitHub 계정이나 저장소 권한 없이 공개 HTTPS로 바로 설치할 수 있다(실제 데이터·API 접근은 사용자의 Cerebro **Service Account** 토큰으로만 인가된다).

| 클라이언트 | 설치 명령 |
|---|---|
| **Claude Code** | `/plugin marketplace add thisiscerebro/cerebro-skills` → `/plugin install cerebro@cerebro-skills`<br>*(GitHub SSH 키가 없는 머신은 `CLAUDE_CODE_PLUGIN_PREFER_HTTPS=1` 권장)* |
| **OpenAI Codex** | `codex plugin marketplace add thisiscerebro/cerebro-skills` 후 `cerebro` 플러그인 설치 |
| **Google Antigravity** | `agy plugin install https://github.com/thisiscerebro/cerebro-skills/plugins/cerebro` *(또는 App Marketplace URL 설치)* |
| **범용 (`skills.sh`)** | `npx skills add -g thisiscerebro/cerebro-skills` *(저장소 내 `.agents/` 생성 방지; Antigravity 전용 지정 시 `-a antigravity`)* |

## 2. 사전 준비 (CLI 설치 및 Service Account 로그인)

플러그인에 번들된 로컬 MCP(`cerebro mcp serve`)와 SDK 모두 `cerebro` 바이너리를 사용한다.

```bash
# macOS / Linux (amd64 · arm64)
curl -fsSL https://resources.cerebro.crafthomelab.com/cli/install.sh | sh

# Windows PowerShell (amd64 · arm64)
# irm https://resources.cerebro.crafthomelab.com/cli/install.ps1 | iex

# 개발자 OAuth 2.1 PKCE 로그인 (SA ID + 비밀번호)
cerebro login

# 또는 헤드리스·컨테이너 환경 (SA 정적 API 키)
# export CEREBRO_API_KEY="cgsa_..."

cerebro doctor
```

## 3. 포함된 분석 하네스 구성 (`plugins/cerebro/`)

| 구성 요소 | 역할 |
|---|---|
| **`cerebro-analyst`** | CLI/인증 진단(Preflight), `cerebro guide --with-datasets` 기반 실시간 접근 가능 카탈로그·서비스 탐색, 5단계 거버넌스 분석 루프(`doc` → `schema` → `lock` → 로컬 DuckDB/`-o out.parquet` → `service-gateway`) |
| **`cerebro-sdk-dev`** | R2 배포 Python(`cerebro-sdk`) / Node(`@cerebro/sdk`) 설치, 단일 영속 세션(`connect()`), Zero-JSON Parquet 핸드오프(`query_polars`/`query_arrow`/`query_pandas`/`queryParquet`), 7종 예외 처리 스캐폴딩 |
| **`cerebro` MCP** | `.mcp.json` (Claude/Codex) · `mcp_config.json` (Antigravity)가 로컬 stdio `cerebro mcp serve`를 자동 연결(OOM 없는 로컬 DuckDB 실행) |
| **`rules/AGENTS.md`** | SA 전용, `unreadDocs` 해소 전 결론 금지, 대용량 stdout 금지 규칙 |

## 4. 확장 로드맵 (도메인 분석 하네스)

핵심 하네스(`cerebro-analyst`, `cerebro-sdk-dev`) 위에 도메인별 전문 분석 스킬(`cerebro-domain-<domain>`)을 독립 스킬로 추가해 나갈 수 있도록 라우팅 경계를 분리해 두었다. 기여 규칙은 [CONTRIBUTING.md](CONTRIBUTING.md)를 참고한다.
