# repo-peek (Claude Code 플러그인)

git clone하거나 받은 저장소·스킬·플러그인을 Claude Code로 열기 전에, **자동으로 실행될 것**(훅, MCP 서버, 플러그인 훅, 스킬 안의 즉시 실행 명령)과 **위험 신호**를 쉬운 한국어로 알려 주는 플러그인이에요. 파일을 읽기만 하고, 인터넷에 연결하지 않고, 파이썬 기본 기능만 써요.

- Claude가 `git clone`을 실행한 직후 받은 폴더를 검사해서 알려 줘요.
- 새 세션을 시작할 때 그 폴더를 빠르게 검사해요.
- `/repo-peek:check <폴더>` 스킬로 원할 때 직접 검사할 수 있어요.
- 파이썬 3.8 이상이 필요해요. Windows에서는 `python3`, `python`, `py` 순서로 찾아요.

자세한 설명, 샘플, 시험 방법은 저장소 첫 화면의 README를 보세요: https://github.com/JinwooKim-git/repo-peek

## English

repo-peek is a Claude Code plugin that tells you, before you open a cloned repository, what will run automatically (hooks, MCP servers, plugin hooks, skill shell injections) and which risky patterns it found. It scans right after Claude runs `git clone` and does a quick scan when a session starts. It only reads files, works offline, and needs Python 3.8 or newer with no extra packages. Set `REPO_PEEK_LANG=en` for English messages. It is a helper, not a guarantee of safety.

License: MIT (see LICENSE).
