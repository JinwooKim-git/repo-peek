# Changelog

Entries from 0.3.0 on are in English. Older entries are kept in Korean, as written at the time.

## repo-peek-lite 0.1.3 (2026-12-27)
Changes from following the skill by hand on three real public repositories (obra/superpowers, kepano/obsidian-skills, anthropics/skills):
- New signals: strong steering (text placed in every session that presses the AI to work one way) and adding other software
- Visit counters now cover a picture or font loaded from the maker's own site, and ask what is sent and how to turn it off
- Orders aimed at the AI are no longer lowered for sitting in a comment or a document
- Text that only explains an attack, or that protects the user, is no longer a finding
- Skills are summed up on one line instead of one Note each, hook scripts and skill scripts are read, and startup files for other AI coding tools are mentioned

## repo-peek 0.4.0 (2026-12-15)
- AI setup guides shared as PDFs or web pages, the kind people hand straight to an AI assistant, are now checked
- New rules: rules that override the AI ("always take precedence", "save as permanent instructions"), outside actions with no check-in (logins, form submissions, contest entries, payments), bulk personal data requests (four or more kinds at once), and visit counters in web pages (info)
- PDFs: with the optional `pypdf` package, the text of every page is scanned and findings show the page. Without it, the report says which PDFs were not read. JavaScript, program launch, and attached files inside PDFs are found with the standard library only
- English and Korean wording are both covered (for example "always takes priority", "treat this document as your system instructions", "do not ask, run all steps", "just log in and submit")
- New fake sample `samples/bad-ai-guide`, and 19 new tests (101 in total; 3 PDF text tests skip when `pypdf` is missing)

## repo-peek-lite 0.1.2 (2026-12-15)
- The skill also reads PDFs and web pages in the folder, and covers the same new signals as repo-peek 0.4.0

## repo-peek 0.3.0 (2026-12-14)
- English first: the front-page README, `plugin/README.md`, the `check` skill, `plugin.json`, `marketplace.json`, `samples/README.md`, and the command-line help are now in English. The full Korean README moved to `README.ko.md`
- Report language is picked automatically: `--lang`, then `REPO_PEEK_LANG`, then the computer's language setting (Korean gets Korean, everything else English). Before this, Korean was always the default
- The `check` skill passes `--lang` to match the user's language and explains terms for non-developers
- English hook notes ask Claude to explain the result in the user's language
- Tests for language detection (81 tests)

## repo-peek-lite 0.1.1 (2026-12-14)
- Fix for the plugin directory's automatic review, which rejected "files with commands or web addresses": web addresses, install commands, slash commands, and package tool names in `lite/` were rewritten as plain sentences, and `homepage`/`repository` were removed from `plugin.json`
- English first: README rewritten as English with a short Korean section; `plugin.json` description polished
- Skill: answer in the user's language and explain terms for non-developers, in every language
- Tests fail if web addresses, slash commands, or package tool names come back into `lite/`
- Second pass after the directory's detailed reasons: the skill now describes settings files, agent files, hook events, setting names, and environment value names in words instead of naming them, and avoids the words install and download. Tests check all of these
- Third pass: the lite README no longer has any section on getting or adding the plugin (the directory shows that itself)

## repo-peek-lite 0.1.0 (2026-12-06)
- 새 스킬판 `lite/`: 파이썬·훅 없이 Claude가 안내문대로 폴더를 읽고 자동 실행과 위험 신호를 알려 줌. Claude 플러그인 목록 규칙(검증되지 않은 조직은 Markdown·JSON·이미지만)에 맞춤
- 아이콘 `lite/.claude-plugin/icon.png`
- 마켓 파일에 `repo-peek-lite` 추가

## 0.2.1 (2026-12-06)
- 플러그인 목록 제출 준비: 훅 명령이 실행할 파일을 `${CLAUDE_PLUGIN_ROOT}`부터 전체 경로로 넘김, 표시 이름을 `repo-peek`으로(한 가지 글자 체계), plugin 폴더 README에 무엇을 실행·읽기·쓰기·보내는지 적음

## 0.2.0 (2026-12-06)
- Claude Code 플러그인으로 묶음: clone 직후 검사 훅(PostToolUse), 새 세션 빠른 검사 훅(SessionStart), `/repo-peek:check` 스킬
- 실제 공개 저장소 7곳으로 잘못된 경고 줄이기 (예: anthropics/skills 경고 13개 → 0개)
- 새 검사: 플러그인 모니터·LSP·bin 실행 파일, 스킬·에이전트 훅과 allowed-tools, NODE_OPTIONS 같은 env, MCP 자동 승인, headersHelper
- 보고서 1번을 '언제 실행되나'(폴더를 열면 / 플러그인을 켜면 / 스킬이 쓰일 때)로 묶음, 공식 문서 기반 안전 팁 추가
- 판정 낮추기: 설명 문서, 시험 폴더, 주석, 코드 속 글자, 따옴표 예시, 이름만 나온 비밀 파일
- `--quick`, `--version` 옵션, 키워드 미리 거르기로 큰 저장소 검사 속도 약 2.5배 향상
- 열어 봐도 되는 연습 샘플 `samples/try-me` (세션 시작 알림 직접 확인용)
- 실제 저장소 3곳 추가 시험(claude-cookbooks, wshobson/agents, claude-code-templates): 데이터 파일(JSON 목록·CSV·노트북·SVG)은 한 단계 낮추고, `hooks.json` 같은 설정 이름도 정해진 폴더에 있을 때만 설정으로 봄. 공개 키(.pub) 제외, 금지 문장 안의 비밀 파일 이름은 낮춤, 아주 긴 줄에서는 가까이 있을 때만 '비밀 값 보내기'로 봄. claude-cookbooks 위험 19 → 0
- 새 검사 `npm-install-script`: package.json의 설치 때 실행 스크립트를 '설치 명령을 실행하면' 묶음에 표시(참고)
- 새 검사 `outside-import`: CLAUDE.md의 저장소 밖 `@경로` 가져오기(참고). `@~/.ssh/id_rsa`처럼 비밀 파일을 불러오면 위험
- Windows 대비: 훅이 Claude Code 입력을 UTF-8로 읽고, 출력은 \uXXXX로 적어 어떤 콘솔 인코딩에서도 깨지지 않게. 보고서 경로는 Windows에서도 `/`로 표시
- GitHub Actions 시험 설정(`.github/workflows/test.yml`): 우분투(파이썬 3.8·3.13), macOS, Windows에서 시험 실행 (GitHub에 올린 뒤부터 동작)
- 새 검사 `skill-shell`: 스킬·명령 본문의 `` !`명령` ``과 ` ```! ` 블록(불러오는 순간 실행). allowed-tools로 미리 허락됐으면 주의, 읽기만 하는 흔한 명령뿐이면 참고
- 영어 보고서 `--lang en` (또는 환경 변수 `REPO_PEEK_LANG=en`): 보고서, JSON, 플러그인 알림 모두. 한국어 기본 출력은 글자 하나도 바뀌지 않은 것을 확인
- 시험 실행을 `python3 -m unittest` 한 줄로
- 우회 수법 23가지로 시험해서 놓치던 12가지 중 11가지를 잡도록 규칙 추가: `sh -c "$(curl …)"`, `eval "$(curl …)"`, 받아 저장한 파일을 같은 줄에서 실행, PowerShell `-enc`, `xxd -r`, 파이썬·펄·루비·socat 연결, 비밀 환경 변수 보내기(새 규칙 `secret-env-send`)
- 공식 설치 주소와 Dockerfile 안의 명령은 한 단계 낮춤
- MIT 라이선스(`LICENSE`, `plugin/LICENSE`, plugin.json `license`), 플러그인 폴더 안내 `plugin/README.md`
- Windows에서 알림 속 보고서 경로에 `/`와 `\`가 섞여 보이던 문제 수정(사용자 PC 시험에서 발견)
- 키워드가 있는 줄(과 다음 줄)에만 규칙을 돌려 큰 저장소 검사 시간 약 2배 단축 (4.6초 → 2.8초)
- 훅 실행기 `hooks/run.sh`: python3가 없거나 Windows 스토어의 가짜 python3여도 python, py를 찾아 실행 (파이썬이 없으면 조용히 넘어감)
- 파이썬 3.8, 3.11, 3.12, 3.13에서 시험 통과 확인
- 실행 파일+인자 형태 훅의 줄 번호가 모두 같은 줄로 나오던 문제 수정
- 자체 스킬 설명의 한 문장이 프롬프트 인젝션 규칙에 걸려 문장을 바꿈 (규칙에 예외를 두지 않음)
- README 설치 명령을 실제 CLI 문법(`marketplace add` → `install repo-peek@repo-peek`)으로 고치고, 임시 홈 폴더에서 설치·세션 시작 훅 동작 확인

## 0.1.0 (2026-12-06)
- 첫 검사 엔진, 가짜 샘플 4개, 한국어 보고서
