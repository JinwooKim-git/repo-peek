# 바뀐 점

## 0.2.0 (2026-12-06)
- Claude Code 플러그인으로 묶음: clone 직후 검사 훅(PostToolUse), 새 세션 빠른 검사 훅(SessionStart), `/repo-peek:check` 스킬
- 실제 공개 저장소 7곳으로 잘못된 경고 줄이기 (예: anthropics/skills 경고 13개 → 0개)
- 새 검사: 플러그인 모니터·LSP·bin 실행 파일, 스킬·에이전트 훅과 allowed-tools, NODE_OPTIONS 같은 env, MCP 자동 승인, headersHelper
- 보고서 1번을 '언제 실행되나'(폴더를 열면 / 플러그인을 켜면 / 스킬이 쓰일 때)로 묶음, 공식 문서 기반 안전 팁 추가
- 판정 낮추기: 설명 문서, 시험 폴더, 주석, 코드 속 글자, 따옴표 예시, 이름만 나온 비밀 파일
- `--quick`, `--version` 옵션, 키워드 미리 거르기로 큰 저장소 검사 속도 약 2.5배 향상
- 열어 봐도 되는 연습 샘플 `samples/try-me` (세션 시작 알림 직접 확인용)
- README 설치 명령을 실제 CLI 문법(`marketplace add` → `install repo-peek@repo-peek`)으로 고치고, 임시 홈 폴더에서 설치·세션 시작 훅 동작 확인

## 0.1.0 (2026-12-06)
- 첫 검사 엔진, 가짜 샘플 4개, 한국어 보고서
