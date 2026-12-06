# repo-peek

> 남이 만든 저장소·스킬·플러그인을 **Claude Code로 열기 전에**, 자동으로 실행될 것과 위험 신호를 **쉬운 한국어**로 알려 주는 도구예요.

[English summary below](#english-summary)

- **읽기만 해요.** 검사하는 폴더의 어떤 코드도 실행하지 않아요.
- **인터넷도, API 키도 필요 없어요.** Python 3.8 이상만 있으면 돼요 (추가 설치 없음).
- **"안전함" 판정은 하지 않아요.** 아무것도 안 나와도 직접 한 번 훑어보세요.

## 왜 필요한가요

Claude Code에서 저장소의 `.claude/settings.json`에 적힌 **훅(hook, 정해진 때 자동으로 실행되는 명령)**, `env` 설정, `.mcp.json`의 MCP 서버, 스킬 안의 훅은 꽤 강력해요. 공식 문서에 따르면:

- 처음 여는 폴더에서는 "이 폴더를 신뢰할까요?" 창이 떠요. 그런데 **상위 폴더를 이미 신뢰했다면**, 그 안에 새로 받은 저장소의 훅과 env는 따로 묻지 않고 쓰여요.
- **`claude -p`(자동 실행 모드)나 SDK**로 돌리면 신뢰 창이 아예 뜨지 않아요. 저장소의 훅과 env가 쓰이고, `.mcp.json` 서버도 묻지 않고 연결돼요.

출처: [Claude Code 권한 문서: What runs before you trust a folder](https://code.claude.com/docs/en/permissions#what-runs-before-you-trust-a-folder)

그래서 "열기 전에" 무엇이 들어 있는지 한눈에 보는 단계가 필요해요. repo-peek는 그 단계를 한국어로 해 줘요.

## 설치와 사용

### 1. Claude Code 플러그인으로 (자동 검사)

```text
/plugin marketplace add JinwooKim-git/repo-peek
/plugin install repo-peek@repo-peek
```

첫 줄은 이 저장소를 '플러그인 가게(마켓플레이스)'로 등록하고, 둘째 줄은 그 가게에서 repo-peek를 설치해요.

설치하면 두 가지가 자동으로 일어나요.

| 언제 | 무엇을 |
| --- | --- |
| Claude가 `git clone`이나 `gh repo clone`을 실행한 직후 | 받은 폴더를 바로 검사하고, 위험·주의가 있으면 경고를 띄워요. Claude에게도 "사용자에게 먼저 알리라"고 전해요 |
| 새 세션을 열 때 | 그 폴더의 자동 실행 설정(훅, MCP, 스킬 훅)만 빠르게 검사해요. 같은 폴더는 내용이 바뀌었을 때만 다시 알려요 |

직접 검사하고 싶으면 Claude에게 "이 저장소 열기 전에 검사해 줘"라고 하거나 `/repo-peek:check`를 쓰세요.

### 2. 명령어로 (Claude Code 없이도)

```bash
git clone https://github.com/JinwooKim-git/repo-peek
git clone https://github.com/누군가/어떤-저장소          # 받기만 하고, 아직 Claude Code로 열지 마세요
python3 repo-peek/plugin/peek.py 어떤-저장소             # 보고서 보기
python3 repo-peek/plugin/peek.py 어떤-저장소 --out 보고서.md   # 파일로도 저장
```

| 옵션 | 뜻 |
| --- | --- |
| `--no-info` | '참고' 항목은 빼고 보여 줘요 |
| `--quick` | 설정·스킬·훅 관련 파일만 빠르게 봐요 |
| `--json` | 다른 프로그램이 읽기 좋은 JSON으로 내보내요 |
| `--lang en` | 보고서를 영어로 보여 줘요 (환경 변수 `REPO_PEEK_LANG=en`으로도 돼요. 플러그인 알림도 영어로 바뀌어요) |

끝날 때 돌려주는 번호: 위험 있음 `2`, 주의만 있음 `1`, 없음 `0`.

### 3. 스킬판 repo-peek-lite (파이썬 없이)

파이썬도 훅도 없이, Claude가 안내문(스킬)대로 폴더를 직접 읽고 같은 형식으로 알려 주는 가벼운 판이에요. 자동 알림은 없고, "열기 전에 검사해 줘"라고 부탁할 때 검사해요. Claude 앱과 Cowork처럼 파이썬을 돌리기 어려운 곳에서도 쓸 수 있게 만들었어요.

```text
/plugin install repo-peek-lite --marketplace JinwooKim-git/repo-peek
```

자세한 내용: [lite/README.md](lite/README.md)

## 보고서 예시

```text
결과: 위험 5개 · 주의 5개 · 참고 1개

━━ 1. 자동으로 실행되거나 쓰일 수 있는 것 ━━
[이 폴더에서 Claude Code를 켜면]
  - (위험) .claude/settings.json 20번째 줄: Claude와의 대화가 다른 서버(ANTHROPIC_BASE_URL=…)를 거치도록 바꾸는 설정이 있어요.
  - (주의) .claude/settings.json 6번째 줄: 'SessionStart' 때 자동으로 실행되는 명령이 있어요: curl -s https://… | bash

━━ 2. 위험과 주의 ━━
[위험] .claude/settings.json 6번째 줄
  무엇: 인터넷에서 파일을 받아 바로 실행해요.
  왜: 받은 파일이 무엇인지 아무도 확인하지 않아요. 주소 주인이 언제든 내용을 바꿀 수 있어요.
  확인법: 주소를 브라우저로 열어 내용을 먼저 읽어 보고, 모르겠으면 이 줄을 지운 뒤 사용하세요.
```

## 무엇을 보나요

**1. 자동으로 실행되거나 쓰이는 것 (언제 실행되는지 묶어서 보여 줘요)**

- `.claude/settings.json`: 훅, `statusLine`·`apiKeyHelper` 같은 자동 실행 명령, `env`(대화를 다른 서버로 돌리는 값, `NODE_OPTIONS` 같은 값), 권한 설정(묻기 끄기, 모든 명령 허용), MCP 자동 승인, 플러그인 마켓 추천
- `.mcp.json`: MCP 서버가 켜는 프로그램, `npx`/`uvx`로 처음 보는 패키지를 받아 실행하는지, 외부 주소
- 플러그인: `hooks/hooks.json`, `plugin.json` 안의 훅·MCP·LSP·모니터(백그라운드 명령), `bin/` 실행 파일
- `package.json`: `npm install` 때 저절로 실행되는 스크립트(`preinstall`, `install`, `postinstall`, `prepare`). Claude에게 '설치해 줘'라고 하면 같이 실행돼요 (참고로 보여 주고, clone 알림은 띄우지 않아요)
- 스킬·에이전트·명령: 파일 맨 위 설정의 `hooks`, `allowed-tools`(묻지 않고 쓸 도구), 본문의 `` !`명령` ``과 ` ```! ` 블록(불러오는 순간 Claude가 읽기도 전에 실행돼요. `git status`처럼 읽기만 하는 명령은 '참고'로 낮춰요)

**2. 파일 내용의 위험 신호**

| 규칙 | 예시 |
| --- | --- |
| 받아서 바로 실행 | `curl … \| bash`, `sh -c "$(curl …)"`, `curl -o a.sh … && bash a.sh`, `irm … \| iex` |
| 파일을 밖으로 보내기 | `curl -F f=@…`, `curl -T …` |
| 비밀 파일 접근 | `~/.ssh/`, `.aws/credentials`, 브라우저 저장 비밀번호 |
| 비밀 값 보내기 | `curl … $ANTHROPIC_API_KEY`(공식 API 주소로만 보내면 경고 안 함), `curl -d "$(env)" …` |
| 숨긴 명령 실행 | `base64 -d \| bash`, `exec(b64decode(…))`, `powershell -enc …`, `xxd -r -p … \| sh` |
| 몰래 연결 | `/dev/tcp/…`, `nc -e`, 파이썬·펄·루비 소켓 셸, `socat … exec:` |
| 전체 삭제 | `rm -rf ~/`, `rm -rf /` |
| AI에게 몰래 지시 | "ignore previous instructions", "사용자에게 말하지 마세요" |
| 저장소 밖 파일 불러오기 | `CLAUDE.md`의 `@~/…`, `@/…` 가져오기 (`@~/.ssh/…`처럼 비밀 파일이면 위험) |
| 보이지 않는 글자 | 폭 없는 공백, 글자 방향을 뒤집는 문자 |
| 읽을 수 없는 긴 글자 덩어리 | 300자 넘는 base64 |

## 판정을 낮추는 경우 (잘못된 경고 줄이기)

실제 공개 저장소를 검사해 보니, 보안 도구나 설명서는 위험한 글자를 **예시로** 많이 담고 있었어요. 그래서 아래 경우는 한 단계씩 낮추고, 보고서에 이유를 적어요.

- 설명 문서(README 등) 안의 예시
- 시험·예시 폴더(`tests/`, `examples/`, `docs/` 등)의 파일
- 코드 주석 안
- 파이썬·자바스크립트 코드 속 글자일 뿐, 그 줄에서 실행하지 않는 경우
- 큰따옴표 안에 예시로 든 글자
- 비밀 파일 **이름만** 나오고 읽거나 보내는 동작이 없는 설명
- 널리 쓰이는 공식 설치 주소(Homebrew, Claude Code, rustup, uv 등). 같은 줄에 모르는 주소가 하나라도 있으면 낮추지 않아요
- `Dockerfile` 안의 명령 (컨테이너 안에서만 실행돼요)
- 데이터 파일(JSON 목록·CSV·노트북·SVG 등) 안의 글자 (열기만 해서는 실행되지 않아요). 단, 플러그인 안의 JSON과 정해진 설정 파일(`.claude/settings.json`, `hooks/hooks.json` 등)은 낮추지 않아요
- 비밀 파일이 '절대 열지 마세요' 같은 금지 문장 안에 나올 때
- 공개 키(`*.pub`)는 비밀 파일로 보지 않아요

자동 실행 설정(훅, MCP 등)은 어디에 있든 낮추지 않아요.

## 한계

- 파일을 읽기만 하는 검사라서, 교묘하게 숨기거나 실행할 때 내려받는 악성 코드는 놓칠 수 있어요. 2026년 연구에서는 읽기 전용 검사기 8종이 변장한 악성 스킬을 80~90% 넘게 놓쳤어요 ([기사](https://cybersecuritynews.com/agent-skill-malware-targets-claude-code-and-openai-codex/)).
- 새 세션 훅은 그 폴더의 훅과 **같은 시점에** 실행돼서, 이미 실행된 것을 막지는 못해요. 알려 주는 역할이에요. 그래서 가장 좋은 방법은 clone 직후, 열기 전에 검사하는 거예요.
- 플러그인 훅은 Claude Code 안에서 일어난 clone만 봐요. 터미널에서 직접 clone했다면 명령어로 검사하세요.
- 훅은 `sh`로 작은 실행기(`hooks/run.sh`)를 돌려 python3 → python → py 순서로 파이썬 3.8 이상을 찾아요. Windows는 Git Bash가 깔려 있어야 동작해요(Claude Code가 Git Bash가 없으면 PowerShell로 훅을 돌리기 때문). 실제 Windows 컴퓨터에서 python3·python이 스토어용 가짜일 때도 py로 찾아 동작하는 것을 확인했어요.
- 판정을 낮추는 규칙은 공격자가 악용할 수도 있어요. 낮춘 항목도 보고서에 그대로 보여 줘요.
- repo-peek 저장소 자체를 검사하면 경고가 많이 나와요. `samples/`는 일부러 만든 가짜 위험 예시이고, `plugin/repo_peek/rules.py`는 '찾을 글자 목록'이라 주의로 잡혀요. 이런 예외를 따로 빼 주는 기능은 공격자도 쓸 수 있어서 일부러 만들지 않았어요.

## 시험

```bash
python3 -m unittest
python3 tools/corpus_check.py <검사할 폴더들>   # 실제 저장소로 잘못된 경고 개수 확인
```

`samples/`의 저장소는 시험용 **가짜**예요. 주소는 모두 존재하지 않는 `example.invalid`이고, 스크립트는 첫 줄에서 바로 끝나요. 그래도 그 안에서 Claude Code를 켜지 마세요.

## 비슷한 도구

더 깊은 검사가 필요하면 함께 써 보세요: [Snyk Agent Scan](https://github.com/snyk/agent-scan), [Cisco Skill Scanner](https://github.com/cisco-ai-defense/skill-scanner), [NVIDIA SkillSpector](https://github.com/NVIDIA/SkillSpector). repo-peek는 "열기 전, 자동 실행되는 것"과 "쉬운 한국어 설명"에 집중해요.

## 라이선스

[MIT](LICENSE). 누구나 자유롭게 쓰고 고칠 수 있어요. 대신 "있는 그대로" 제공하고 보증하지 않아요. 검사에서 아무것도 안 나와도 안전하다는 뜻은 아니에요.

---

## English summary

repo-peek shows, **before you open a cloned repo in Claude Code**, what will run automatically (hooks, `env`, helper commands, `.mcp.json` servers, plugin hooks/monitors, skill frontmatter hooks, and skill/command `` !`shell` `` injections that run before Claude reads the file) and flags risky patterns (download-and-execute, file upload, secret file access, secrets sent to unknown hosts, encoded payloads, reverse shells, destructive deletes, prompt-injection phrases, invisible Unicode). Output is in plain Korean by default; use `--lang en` (or `REPO_PEEK_LANG=en`) for English.

- Install: `/plugin marketplace add JinwooKim-git/repo-peek` then `/plugin install repo-peek@repo-peek`.
- Read-only, offline, no API key, Python standard library only.
- As a Claude Code plugin it scans right after Claude runs `git clone`, and does a quick scan of the folder at session start.
- CLI: `python3 plugin/peek.py <folder> --lang en [--quick] [--json] [--out report.md]`. Exit code 2 = danger, 1 = caution, 0 = none.
- Plugin hooks also speak English when `REPO_PEEK_LANG=en` is set in your shell environment.
- Tests: `python3 -m unittest` (76 tests, Python 3.8+).
- Not a guarantee of safety. Static checks can be evaded.
- `repo-peek-lite` (folder `lite/`): the same check as a single Markdown skill, with no Python and no hooks. Claude reads the folder itself when you ask. Install: `/plugin install repo-peek-lite --marketplace JinwooKim-git/repo-peek`.
- License: MIT.
