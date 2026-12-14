# repo-peek (Claude Code plugin)

Before you open a cloned or downloaded repository, skill, or plugin in Claude Code, repo-peek tells you **what would run automatically** (hooks, MCP servers, plugin hooks, shell commands that run the moment a skill loads) and **which lines look risky**, in plain words. It only reads files, never connects to the internet, and uses nothing but the Python standard library (plus `pypdf` for PDF text, if you have it).

- Right after Claude runs `git clone`, it scans the new folder and tells you.
- When a new session starts, it quickly scans that folder.
- Use the `/repo-peek:check <folder>` skill to check whenever you like.
- Needs Python 3.8 or newer. On Windows it looks for `python3`, then `python`, then `py`.
- Optional: with the `pypdf` package installed, it also reads the text of PDF files (AI setup guides are often shared as PDFs).
- Language: English or Korean. It follows `REPO_PEEK_LANG` (en or ko) if set, otherwise your computer's language setting (Korean computers get Korean, everything else English).

## What it runs, reads, writes, and sends

- **Runs:** two hooks use `sh` to run `hooks/run.sh`, which finds a local Python and runs `hooks/after_bash.py` (after each Bash tool call, scanning only when the command was `git clone` or `gh repo clone`) or `hooks/on_start.py` (at session start). It runs no other programs.
- **Reads:** only the files of the folder that was just cloned or where the session was opened. It never scans your whole home folder.
- **Writes:** scan reports and a "folders already reported" record, only in the plugin data folder that Claude Code provides (`CLAUDE_PLUGIN_DATA`). It never changes or deletes files in the scanned folder.
- **Sends:** nothing. It makes no network connections. Results appear as an on-screen notice and as a short note asking Claude to tell you first.
- `repo_peek/rules.py` and `repo_peek/en.py` contain the *shapes* of dangerous commands it looks for (regular expressions and explanations). They are compared as text and never run.

For details, samples, and how to run the tests, see the README on the repository's front page: https://github.com/JinwooKim-git/repo-peek

## 한국어 안내

git clone하거나 받은 저장소·스킬·플러그인을 Claude Code로 열기 전에, 자동으로 실행될 것과 위험 신호를 쉬운 말로 알려 주는 플러그인이에요. 파일을 읽기만 하고 인터넷에 연결하지 않아요. 보고서 언어는 컴퓨터 언어 설정을 따라요(한국어 컴퓨터면 한국어). 항상 한국어로 받고 싶으면 환경 변수 `REPO_PEEK_LANG=ko`를 설정하세요. 자세한 한국어 설명은 저장소의 README.ko.md에 있어요.

License: MIT (see LICENSE).
