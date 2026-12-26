# Contributing Domain Analysis Skills to `cerebro-skills`

이 저장소는 Cerebro Platform 에이전트 분석 하네스의 **Public 플러그인**이다. 신규 도메인 분석 스킬을 추가할 때 아래 계약을 준수한다.

## 1. 네이밍 및 하네스 역할 분리

- **도메인 분석 스킬 이름**: `plugins/cerebro/skills/cerebro-domain-<domain>/` (`SKILL.md`의 `name`은 디렉터리명과 완전 일치).
- **역할 분리**:
  - `cerebro-analyst`: CLI 설치/SA 인증, 실시간 카탈로그·서비스 탐색, 일반 거버넌스 규칙 담당.
  - `cerebro-sdk-dev`: Python/Node SDK 설치, `connect()`, Zero-JSON Parquet, 7종 예외 처리 담당.
  - `cerebro-domain-<domain>`: 특정 도메인(예: 부동산·거시경제·교통·상권 등)의 해석 주의사항, 조인 키 규약, 대표 지표 산식, 분석 레시피만 집중.

## 2. `SKILL.md` 품질 규격

- **YAML Frontmatter `description` (40~1024자)**: **What**(무엇을 분석하는지) + **When**(어떤 사용자 질의/데이터셋에서 활성화할지) + **Boundary**(설치/일반 CLI/SDK 요청은 각각 `cerebro-analyst`, `cerebro-sdk-dev`와 겹치지 않게 경계 명시)를 모두 적는다.
- **Progressive Disclosure**: `SKILL.md` 본문은 500줄 이하(권장 150~220줄)의 라우팅·워크플로 중심으로 유지하고, 테이블 정의나 세부 산식은 1-depth `references/*.md`로 분리한다.
- **실시간 검증 우선**: 특정 스냅샷 ID나 일시적 수치 대신 `cerebro dataset schema` / `cerebro dataset doc` 확인 절차를 안내한다.

## 3. 공개 저장소 보안 규칙

- `cgsa_`, `cgao_`, `cgrt_`, `cgat_`, `cgst_` 실제 토큰이나 API 키 예시 문자열, 사설 IP, 비공개 내부 호스트를 절대 커밋하지 않는다.
- 훅(Hooks)은 Claude Code와 Antigravity 간 스키마 차이로 v1 플러그인 번들에서 금지한다(`validate_skills.py`가 차단).

## 4. 버전 동기화 및 검증

스킬·매니페스트가 변경되면 아래 3개 파일의 `version`을 함께 올린다(`.claude-plugin/marketplace.json`에는 `version`을 중복 기재하지 않는다).

- `plugins/cerebro/.claude-plugin/plugin.json`
- `plugins/cerebro/.codex-plugin/plugin.json`
- `plugins/cerebro/.antigravity-plugin/plugin.json`

PR 전에 `.agents/skills/` 미러 동기화 및 로컬 검증을 실행한다(CI는 무인자 `validate_skills.py`로 일치 여부를 강제한다):

```bash
python3 scripts/validate_skills.py --sync
```
