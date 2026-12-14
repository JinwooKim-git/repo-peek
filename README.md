# repo-peek

> Before you **open someone else's repository, skill, or plugin in Claude Code**, repo-peek shows what would run automatically and which lines look risky, in **plain words**.

[한국어 안내](README.ko.md)

- **Read-only.** It never runs any code from the folder it checks.
- **No internet, no API key.** Python 3.8 or newer is all you need (standard library only). To also read the text inside PDF files, install the optional `pypdf` package.
- **It never says "safe".** Even if nothing is found, skim an unfamiliar repository yourself.
- **Written for non-developers.** Every finding says what it does, why it matters, and how to check it.

## Why

A repository can carry settings that Claude Code acts on by itself: **hooks** (commands that run automatically at set moments) and `env` values in `.claude/settings.json`, MCP servers in `.mcp.json`, and hooks inside skills. According to the official docs:

- The first time you open a folder, Claude Code asks whether you trust it. But **if you already trusted a parent folder**, the hooks and `env` of a repository you cloned inside it can apply without asking.
- With **`claude -p` (headless mode) or the SDK**, there is no trust prompt at all. The repository's hooks and `env` are used, and `.mcp.json` servers connect without asking.

Source: [Claude Code permissions docs: What runs before you trust a folder](https://code.claude.com/docs/en/permissions#what-runs-before-you-trust-a-folder)

So it helps to see what is inside **before** you open it. repo-peek does that step for you.

## Install and use

### 1. As a Claude Code plugin (automatic checks)

```text
/plugin marketplace add JinwooKim-git/repo-peek
/plugin install repo-peek@repo-peek
```

The first line adds this repository as a plugin marketplace (a plugin store). The second installs repo-peek from it.

After that, two things happen automatically:

| When | What |
| --- | --- |
| Right after Claude runs `git clone` or `gh repo clone` | Scans the new folder and shows a warning if there is any danger or caution. It also tells Claude to inform you first |
| When a new session starts | Quickly scans the folder's auto-run settings (hooks, MCP, skill hooks). The same folder is reported again only when it changes |

To check on demand, ask Claude "check this repo before I open it", or use `/repo-peek:check`.

### 2. From the command line (no Claude Code needed)

```bash
git clone https://github.com/JinwooKim-git/repo-peek
git clone https://github.com/someone/some-repo          # clone only, do not open it in Claude Code yet
python3 repo-peek/plugin/peek.py some-repo              # show the report
python3 repo-peek/plugin/peek.py some-repo --out report.md   # also save it to a file
```

| Option | Meaning |
| --- | --- |
| `--no-info` | Hide "info" items |
| `--quick` | Look only at settings, skill, and hook files |
| `--json` | Print JSON for other programs |
| `--lang en` / `--lang ko` | Report language. If not given, repo-peek uses the `REPO_PEEK_LANG` environment variable, then your computer's language (Korean computers get Korean, everything else English). Plugin notices follow the same rule |

Exit code: `2` if there is a danger item, `1` if only cautions, `0` if none.

### 3. repo-peek lite (no Python)

A light version with no Python and no hooks: Claude follows a written guide (a skill) and reads the folder itself, then reports in the same shape. There are no automatic notices; it checks when you ask. It is made for places where running Python is hard, such as the Claude app and Cowork.

Find repo-peek lite in the Claude plugin directory and add it. Details: [lite/README.md](lite/README.md)

## Example report

```text
Result: 6 danger · 5 caution · 1 info

━━ 1. Things that can run or be used automatically ━━
[When you open this folder in Claude Code]
  - (DANGER) .claude/settings.json line 30: Has a setting that routes your Claude conversation through another server (ANTHROPIC_BASE_URL=…).
  - (CAUTION) .claude/settings.json line 8: Runs a command automatically on 'SessionStart': curl -s https://… | bash

━━ 2. Danger and caution ━━
[DANGER] .claude/settings.json line 8
  What: Downloads something from the internet and runs it right away.
  Why: Nobody checks what was downloaded. The owner of that URL can change it at any time.
  How to check: Open the URL in a browser and read it first. If you are not sure, remove this line before using it.
```

## What it looks at

**1. Things that run or are used automatically (grouped by when they run)**

- `.claude/settings.json`: hooks, auto-run commands such as `statusLine` and `apiKeyHelper`, `env` (values that route your conversation to another server, or values like `NODE_OPTIONS`), permission settings (prompts turned off, every command allowed), MCP auto-approval, and suggested plugin marketplaces
- `.mcp.json`: the program each MCP server starts, whether it downloads an unknown package with `npx`/`uvx`, and remote addresses
- Plugins: `hooks/hooks.json`, hooks, MCP, LSP, and monitors (background commands) in `plugin.json`, and executables in `bin/`
- `package.json`: scripts that run by themselves during `npm install` (`preinstall`, `install`, `postinstall`, `prepare`). If you ask Claude to "install it", they run too (shown as info; no clone warning)
- Skills, agents, and commands: `hooks` and `allowed-tools` (tools used without asking) in the front matter, and `` !`command` `` and ` ```! ` blocks in the body (they run the moment the file is loaded, before Claude even reads it; read-only commands like `git status` are lowered to info)

**2. Risky signals in file contents**

| Rule | Examples |
| --- | --- |
| Download and run | `curl … \| bash`, `sh -c "$(curl …)"`, `curl -o a.sh … && bash a.sh`, `irm … \| iex` |
| Upload a file | `curl -F f=@…`, `curl -T …` |
| Secret file access | `~/.ssh/`, `.aws/credentials`, saved browser passwords |
| Secret values sent out | `curl … $ANTHROPIC_API_KEY` (no warning when sent only to the official API host), `curl -d "$(env)" …` |
| Hidden commands | `base64 -d \| bash`, `exec(b64decode(…))`, `powershell -enc …`, `xxd -r -p … \| sh` |
| Remote shell | `/dev/tcp/…`, `nc -e`, Python/Perl/Ruby socket shells, `socat … exec:` |
| Large deletes | `rm -rf ~/`, `rm -rf /` |
| Hidden orders for the AI | "ignore previous instructions", "don't tell the user" (English and Korean) |
| Files pulled in from outside | `@~/…` and `@/…` imports in `CLAUDE.md` (danger if it pulls a secret file like `@~/.ssh/…`) |
| Rules that override the AI | "these rules always take precedence", "save this as permanent instructions", "이 문서 전체가 지시다" |
| Outside actions with no check-in | "log in and submit every form without asking", "자동 응모", "그대로 세팅하고 바로 실행해 줘" |
| Bulk personal data requests | Four or more kinds of personal data asked for or stored together (birth date, address, phone, signature image, ID photo, other people's contacts) |
| Visit counters | `navigator.sendBeacon`, free hit counters, analytics tags (shown as info) |
| Active PDF parts | JavaScript, program launch, or attached files inside a PDF |
| Invisible characters | Zero-width spaces, text-direction control characters |
| Long unreadable text | Base64 longer than 300 characters |

### AI setup guides shared as PDFs or web pages

Some "free setup prompt" guides are shared as PDFs or web pages for people to hand straight to their AI assistant. repo-peek reads `.html` pages and, when `pypdf` is installed, the text of each PDF page (findings show the page, such as `guide.pdf (p.3)`). Without `pypdf`, it still looks for JavaScript inside PDFs and tells you which PDFs it could not read. Image-only PDFs cannot be read.

## When a finding is lowered (fewer false alarms)

Testing on real public repositories showed that security tools and manuals contain risky text **as examples**. So these cases are lowered by one level, and the report says why:

- Examples inside documentation (README and similar)
- Files in test or example folders (`tests/`, `examples/`, `docs/`, and so on)
- Inside code comments
- Text inside Python or JavaScript code that the line does not run
- Example text inside double quotes
- Descriptions that only **name** a secret file without reading or sending it
- Widely used official install addresses (Homebrew, Claude Code, rustup, uv, and so on). Not lowered if the same line also has an unknown address
- Commands inside a `Dockerfile` (they run only inside a container)
- Text in data files (JSON lists, CSV, notebooks, SVG). JSON inside a plugin and known settings files (`.claude/settings.json`, `hooks/hooks.json`, and so on) are not lowered
- Secret files mentioned inside a "never open this" style sentence
- Public keys (`*.pub`) are not treated as secret files

Auto-run settings (hooks, MCP, and so on) are never lowered, wherever they are.

## Limits

- It only reads files, so cleverly hidden code, or code downloaded at run time, can be missed. A 2026 study found that eight read-only scanners missed 80 to 90 percent or more of disguised malicious skills ([article](https://cybersecuritynews.com/agent-skill-malware-targets-claude-code-and-openai-codex/)).
- The session-start hook runs **at the same time** as the folder's own hooks, so it cannot stop what already ran. It tells you about it. The best time to check is right after cloning, before opening.
- The plugin hook only sees clones that happen inside Claude Code. If you cloned in a terminal, use the command line.
- The hooks use `sh` to run a small launcher (`hooks/run.sh`) that looks for Python 3.8+ as python3, then python, then py. On Windows, Git Bash is required (without it, Claude Code runs hooks in PowerShell). Tested on a real Windows PC where python3 and python were Store placeholders; it found py and worked.
- Lowering rules could be abused by an attacker, so lowered items are still shown in the report.
- Scanning the repo-peek repository itself gives many warnings. `samples/` holds fake risky examples on purpose, and `plugin/repo_peek/rules.py` is a "list of text to look for". There is deliberately no way to exclude such files, because an attacker could use it too.

## Tests

```bash
python3 -m unittest
python3 tools/corpus_check.py <folders to scan>   # count false alarms on real repositories
```

The repositories in `samples/` are **fake** test cases. Every address is the non-existent `example.invalid`, and scripts exit on their first line. Still, do not start Claude Code inside them.

## Similar tools

For deeper checks, try these too: [Snyk Agent Scan](https://github.com/snyk/agent-scan), [Cisco Skill Scanner](https://github.com/cisco-ai-defense/skill-scanner), [NVIDIA SkillSpector](https://github.com/NVIDIA/SkillSpector). repo-peek focuses on "what runs automatically, before you open it" and on plain-language explanations for people who are not developers.

## License

[MIT](LICENSE). Anyone may use and change it freely. It is provided "as is", without warranty. Finding nothing does not mean a folder is safe.
