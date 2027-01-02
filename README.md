# Cerebro Skills — Agent Analysis Harness

[Cerebro Platform](https://cerebro.crafthomelab.com)(콘솔: `https://console.cerebro.crafthomelab.com`) 데이터셋·외부 데이터 원천(`source-gateway`, 레거시 별칭 `service-gateway`)·읽기 전용 도메인 인사이트 모형(`insight-gateway`)을 **`cerebro` CLI(로컬 DuckDB `v2.0.1`) · Python(`cerebro-sdk`) / TypeScript(`@cerebro/sdk`) SDK 우선**으로 탐색·분석하기 위한 **Claude Code · OpenAI Codex · Google Antigravity** 호환 플러그인 및 분석 하네스 저장소다(쉘 미지원 클라이언트를 위한 호환용 로컬 `cerebro mcp serve` 번들 포함).

## 1. 플러그인 · 스킬 설치 및 업그레이드

GitHub 계정이나 저장소 권한 없이 공개 HTTPS로 바로 설치할 수 있다(실제 데이터·API·인사이트 접근은 사용자의 Cerebro **Agent (Service Account)** 토큰으로만 인가된다).

| 클라이언트 | 초기 설치 명령 | 업그레이드 / 자동 업데이트 |
|---|---|---|
| **통합 업그레이드 (`v0.3.1+`)** | 아래 `install.sh` / `install.ps1` 1회 실행 | **`cerebro upgrade`** *(CLI 바이너리 + 설치된 Claude Code · Antigravity 플러그인 동시 최신화; 확인만 할 때는 `cerebro upgrade --check`)* |
| **Claude Code** | `/plugin marketplace add thisiscerebro/cerebro-skills` → `/plugin install cerebro@cerebro-skills`<br>*(SSH 키가 없는 머신은 `CLAUDE_CODE_PLUGIN_PREFER_HTTPS=1` 권장)* | `/plugin` → **Marketplaces** → `cerebro-skills` → **Auto-update 활성화**(권장) 또는 `cerebro upgrade` 후 `/reload-plugins` |
| **OpenAI Codex** | `codex plugin marketplace add thisiscerebro/cerebro-skills` 후 `cerebro` 플러그인 설치 | 마켓플레이스 갱신 또는 `cerebro` 플러그인 제거 후 재설치 |
| **Google Antigravity** | **로컬**: `agy plugin install https://github.com/thisiscerebro/cerebro-skills/plugins/cerebro`<br>**Remote(`cerebro-cloud`)**: 프로젝트에 `thisiscerebro/cerebro-skills` 저장소 연결 시 `.agents/skills/`에서 자동 로드 | **로컬**: `cerebro upgrade`<br>**Remote**: `main` 머지 시 새 대화마다 최신본 자동 반영 |
| **범용 (`skills.sh`)** | `npx skills add -g thisiscerebro/cerebro-skills` *(Antigravity 전용 지정 시 `-a antigravity`)* | `npx skills@latest update` |

## 2. 사전 준비 (CLI 설치·통합 업그레이드 및 Service Account 로그인)

`cerebro` CLI(`dataset` · `source` · `insight` · `kit`), Python/TypeScript SDK, 호환용 로컬 MCP(`cerebro mcp serve`) 모두 로컬 `cerebro` 바이너리를 사용한다. 또한 `cerebro-analyst` 스킬은 세션 시작(Preflight) 시 24시간 캐시로 새 릴리스를 감지(`updateAvailable`)하면 `cerebro upgrade`를 안내·실행한다.

```bash
# macOS / Linux (amd64 · arm64) — 최초 1회 부트스트랩 설치
curl -fsSL https://resources.cerebro.crafthomelab.com/cli/install.sh | sh

# Windows PowerShell (amd64 · arm64)
# irm https://resources.cerebro.crafthomelab.com/cli/install.ps1 | iex

# 이후 CLI + 설치된 에이전트 플러그인 통합 업그레이드
cerebro upgrade

# 개발자 OAuth 2.1 PKCE 로그인 (SA ID + 비밀번호)
cerebro login

# 또는 헤드리스·컨테이너 환경 (SA 정적 API 키)
# export CEREBRO_API_KEY="cgsa_..."

cerebro doctor
```

## 3. 포함된 분석 하네스 구성 (`plugins/cerebro/`)

| 구성 요소 | 역할 |
|---|---|
| **`cerebro-analyst`** | **CLI 우선(CLI-first)** 분석 하네스: CLI/인증 진단(Preflight), `cerebro guide` · `dataset/source/insight/kit list` 실시간 카탈로그 탐색, 6단계 거버넌스 분석 루프(`doc` → `schema` → `cerebro.lock` 스냅샷·리비전 잠금 → 로컬 DuckDB/`-o out.parquet` → `source-gateway` → `insight-gateway` 읽기 전용 GraphQL·What-if 시뮬레이션) |
| **`cerebro-app-dev`** | 인터랙티브 공간·지도·차트 분석 웹앱 빌더 하네스: `cerebro kit` 카탈로그·해시 잠금, `cerebro app init/dev/start` 고정 로컬 오리진(`127.0.0.1:43110`) BFF + 로컬 사용자 상태(`.cerebro/local_user.sqlite`), `@cerebro/vis` 상용/오픈 지도 4종(`kakao-maps`·`naver-maps`·`google-maps`·`maplibre-deckgl` + `rawMap` 탈출구) · TradingView 시계열(`NULL` 공백·`epistemic` 스타일) · 거버넌스 배지 · `.env` BYOK |
| **`cerebro-sdk-dev`** | R2 배포 Python(`cerebro-sdk`) / Node(`@cerebro/sdk`) 설치, 단일 영속 세션(`connect()`), Zero-JSON Parquet 핸드오프(`query_polars`/`query_arrow`/`query_pandas`/`queryParquet`), `call_source`(`call_service` 호환)·`query_insight`·`list_kits`·`create_issue` 대칭 호출, 7종 예외 처리 스캐폴딩 |
| **`cerebro-issue-reporter`** | 분석 중 발견한 6종 이슈(신규 데이터셋·데이터셋 오류·인사이트 오류·가이드 보강·외부 데이터 원천·CLI/SDK 도구)를 2,000자 규약·시각 차트(`--attach`)·로컬 CLI 순환 진단 로그(`--include-cli-logs`)와 함께 발행하고 상태(`issued` → `checked` → `progressing` → `completed`/`rejected`) 및 코멘트 스레드를 추적 |
| **`cerebro` MCP (호환·보조)** | `.mcp.json` (Claude/Codex) · `mcp_config.json` (Antigravity)이 로컬 stdio `cerebro mcp serve`를 호환 번들로 유지(쉘 실행이 가능한 환경에서는 컨텍스트 절약을 위해 CLI·SDK를 우선 사용) |
| **`rules/AGENTS.md`** | SA 전용, **CLI·SDK 우선 및 MCP 호출 최소화**, SQL·인사이트·시각화 키트 가이드/스키마 선행 확인, 결측(`null`) `0`·`(0,0)` 대체 금지, `unreadDocs` 해소 전 결론 금지, 대용량 stdout 금지 규칙 |

## 4. 확장 로드맵 (도메인 분석 하네스)

핵심 하네스(`cerebro-analyst`, `cerebro-sdk-dev`) 위에 도메인별 전문 분석 스킬(`cerebro-domain-<domain>`)을 독립 스킬로 추가해 나갈 수 있도록 라우팅 경계를 분리해 두었다. 기여 규칙은 [CONTRIBUTING.md](CONTRIBUTING.md)를 참고한다.
