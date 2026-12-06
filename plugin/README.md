# repo-peek (Claude Code 플러그인)

git clone하거나 받은 저장소·스킬·플러그인을 Claude Code로 열기 전에, **자동으로 실행될 것**(훅, MCP 서버, 플러그인 훅, 스킬 안의 즉시 실행 명령)과 **위험 신호**를 쉬운 한국어로 알려 주는 플러그인이에요. 파일을 읽기만 하고, 인터넷에 연결하지 않고, 파이썬 기본 기능만 써요.

- Claude가 `git clone`을 실행한 직후 받은 폴더를 검사해서 알려 줘요.
- 새 세션을 시작할 때 그 폴더를 빠르게 검사해요.
- `/repo-peek:check <폴더>` 스킬로 원할 때 직접 검사할 수 있어요.
- 파이썬 3.8 이상이 필요해요. Windows에서는 `python3`, `python`, `py` 순서로 찾아요.

## 무엇을 실행하고, 읽고, 쓰고, 보내나요

- **실행:** 훅 두 개가 `sh`로 `hooks/run.sh`를 돌리고, 이 실행기가 컴퓨터에 있는 파이썬으로 `hooks/after_bash.py`(Bash 도구를 쓴 뒤마다, 명령이 `git clone`·`gh repo clone`일 때만 검사) 또는 `hooks/on_start.py`(새 세션 시작 때)를 실행해요. 그 밖의 프로그램은 실행하지 않아요.
- **읽기:** 방금 받은 폴더나 세션을 연 폴더의 파일만 읽어요. 홈 폴더 전체는 검사하지 않아요.
- **쓰기:** 검사 보고서와 '이미 알린 폴더' 기록을 Claude Code가 정해 주는 플러그인 데이터 폴더(`CLAUDE_PLUGIN_DATA`)에만 저장해요. 검사한 폴더의 파일은 고치거나 지우지 않아요.
- **보내기:** 인터넷에 연결하지 않고 아무 데도 보내지 않아요. 결과는 화면 알림과, 사용자에게 먼저 알리라는 짧은 안내로 Claude에게만 전달돼요.
- `repo_peek/rules.py`와 `repo_peek/en.py`에는 찾아낼 위험한 명령의 *모양*(정규식과 설명 글)이 들어 있어요. 글자로 비교만 하고 실행하지 않아요.

자세한 설명, 샘플, 시험 방법은 저장소 첫 화면의 README를 보세요: https://github.com/JinwooKim-git/repo-peek

## English

repo-peek is a Claude Code plugin that tells you, before you open a cloned repository, what will run automatically (hooks, MCP servers, plugin hooks, skill shell injections) and which risky patterns it found. It scans right after Claude runs `git clone` and does a quick scan when a session starts. It only reads files, works offline, and needs Python 3.8 or newer with no extra packages. Set `REPO_PEEK_LANG=en` for English messages. It is a helper, not a guarantee of safety.

What it runs, reads, writes, and sends: two hooks run `hooks/run.sh` with `sh`, which finds a local Python and runs `hooks/after_bash.py` (after each Bash tool call, scanning only when the command was `git clone` or `gh repo clone`) or `hooks/on_start.py` (at session start). It reads only the files of the folder that was just cloned or opened, writes reports only to the plugin data folder (`CLAUDE_PLUGIN_DATA`), never changes the scanned files, makes no network connections, and sends nothing anywhere. The rule files contain the text patterns of dangerous commands it looks for; they are compared as text and never run.

License: MIT (see LICENSE).
