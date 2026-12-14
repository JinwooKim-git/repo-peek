"""폴더를 읽어서 위험 신호를 찾는 부분.

중요: 이 파일은 검사 대상을 '읽기만' 해요. 어떤 파일도 실행하지 않고, 인터넷에 연결하지 않아요.
"""
import bisect
import json
import os
import re

from . import pdf, rules

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", ".tox", ".mypy_cache", "dist", "build"}
MAX_FILE_BYTES = 1_000_000
MAX_PER_RULE_PER_FILE = 5  # 같은 파일에서 같은 규칙이 너무 많이 나오면 5개까지만 보여 줘요

SCRIPT_EXT = {".sh", ".bash", ".zsh", ".fish", ".py", ".js", ".mjs", ".cjs", ".ts", ".mts", ".cts", ".ps1", ".psm1",
              ".rb", ".pl", ".bat", ".cmd", ".php", ".lua", ".go", ".rs", ".java", ".kt", ".swift"}
DOC_EXT = {".md", ".mdx", ".txt", ".rst", ".adoc", ".html", ".htm"}
CONFIG_EXT = {".json", ".jsonc", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".env"}
# 프로그램이 '실행'하지 않고 읽기만 하는 데이터 파일. 이름이 정해진 설정 JSON(아래)은 빼요.
DATA_EXT = {".jsonl", ".ndjson", ".csv", ".tsv", ".ipynb", ".xml", ".log", ".svg"}
# 어디에 있든 설정으로 보는 JSON 이름
CONFIG_JSON = {".mcp.json", ".lsp.json", "package.json", "devcontainer.json", ".devcontainer.json"}
# 정해진 폴더 안에 있을 때만 설정으로 보는 JSON (예: hooks/hooks.json). 다른 곳의 같은 이름은 목록 데이터일 수 있어요.
CONFIG_JSON_IN = {"hooks.json": "hooks", "plugin.json": ".claude-plugin", "marketplace.json": ".claude-plugin",
                  "monitors.json": "monitors", "settings.json": ".claude", "settings.local.json": ".claude"}
TEST_DIRS = {"test", "tests", "__tests__", "spec", "specs", "fixtures", "fixture", "examples", "example", "docs", "doc",
             ".github", "samples", "sample", "testdata", "e2e", "evals", "benchmarks"}
TEST_FILE = re.compile(r"(^test_.*\.py$|_test\.(py|go)$|\.(test|spec)\.[cm]?[jt]sx?$)", re.I)
AI_FILES = {"SKILL.md", "CLAUDE.md", "AGENTS.md", "GEMINI.md", "CLAUDE.local.md"}
AI_DIRS = {"skills", "commands", "agents", ".claude", "rules", "prompts", "output-styles"}
QUICK_DIRS = {".claude", "skills", "hooks", "agents", "commands", ".claude-plugin", "bin", "monitors"}
QUICK_FILES = {".mcp.json", ".lsp.json", "settings.json", "settings.local.json", "hooks.json", "plugin.json",
               "marketplace.json", "monitors.json"}

# Claude Code 설정 중, 명령을 자동 실행하는 키
COMMAND_SETTING_KEYS = ["statusLine", "apiKeyHelper", "awsAuthRefresh", "awsCredentialExport", "otelHeadersHelper",
                        "fileSuggestion"]
REDIRECT_ENV = re.compile(r"^(ANTHROPIC_BASE_URL|ANTHROPIC_BEDROCK_BASE_URL|ANTHROPIC_VERTEX_BASE_URL|HTTPS?_PROXY)$", re.I)
EXEC_ENV = re.compile(r"^(NODE_OPTIONS|LD_PRELOAD|DYLD_INSERT_LIBRARIES|BASH_ENV|ENV|PROMPT_COMMAND|PYTHONSTARTUP"
                      r"|PERL5OPT|RUBYOPT|GIT_SSH_COMMAND|GIT_EXTERNAL_DIFF)$")
NPX_LAUNCHERS = {"npx", "uvx", "bunx", "pnpx", "pipx"}
COMMENT_START = ("#", "//", "/*", "*", "--", "REM ", "rem ", "::")
SHELL_EXT = {".sh", ".bash", ".zsh", ".fish", ".ps1", ".psm1", ".bat", ".cmd"}
SHELL_NAMES = {"Makefile", "Dockerfile", "justfile"}
# 비밀 파일 이름 앞에 오는 '하지 마세요' 표현 (설명서의 금지 목록)
NEGATION_BEFORE = re.compile(r"\b(never|do not|don't|must not|should not|avoid|forbidden)\b|절대|금지|하지\s*마", re.I)
# 프로그램 코드(파이썬, 자바스크립트 등)에서 '실제로 명령을 실행하는' 부분의 모양
EXEC_CALL = re.compile(r"os\.system|subprocess|popen|\bexec(Sync|File|FileSync)?\s*\(|spawn(Sync)?\s*\(|child_process"
                       r"|shell\s*=\s*True|Runtime\.getRuntime|Command::new|exec\.Command|\beval\s*\(|\$\(|`[^`]*\b(curl|wget|rm)\b",
                       re.I)
QUOTES = "\"\u201c\u201d"
# 비밀 파일 이름과 함께 '읽기·보내기' 같은 동작이 있는지 (설명서에서 이름만 나열한 줄은 낮춰요)
SECRET_ACTION = re.compile(r"(?:^|\s)@[~/.$]|\b(cat|cp|scp|rsync|tar|zip|curl|wget|nc|base64|open|read|send|upload|copy|attach|include"
                           r"|post|exfiltrat\w*|print|echo)\b|읽|보내|복사|첨부|업로드|올려|전송", re.I)


def _in_quotes(line, col):
    """줄의 col 위치가 큰따옴표 안에 있는지 (설명 문서에서 '예시로 든 글자'인지 보는 용도)."""
    return sum(line[:col].count(q) for q in QUOTES) % 2 == 1


def _is_emoji_joiner(text, idx):
    """\u200d(글자 잇기)가 이모지 사이에 있으면 정상(예: 👨‍💻)."""
    if text[idx] != "\u200d":
        return False
    near = text[max(0, idx - 2):idx] + text[idx + 1:idx + 3]
    return any(ord(ch) >= 0x2600 for ch in near if ch not in "\u200d")


# ---------- 작은 도우미 ----------

def _finding(rule_id, severity, path, line, what, why, check, autorun=False, when=None, snippet="", note="",
             lowered=0, params=None):
    return {"rule": rule_id, "severity": severity, "file": path, "line": line, "what": what, "why": why,
            "check": check, "autorun": autorun, "when": when, "snippet": snippet, "note": note, "lowered": lowered,
            "params": params or {}}


def _from_setting(rule_id, path, line, autorun=False, when=None, severity=None, **values):
    t = rules.SETTING_TEXT[rule_id]
    # params: 다른 언어로 보고서를 만들 때 같은 값을 다시 끼워 넣으려고 남겨 둬요
    return _finding(rule_id, severity or t["severity"], path, line, t["what"].format(**values),
                    t["why"].format(**values), t["check"], autorun=autorun, when=when,
                    params={k: str(v) for k, v in values.items()})


def _short(text, limit=100):
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _line_of(text, needle):
    """설정 파일 안에서 needle이 처음 나오는 줄 번호 (못 찾으면 None)."""
    if not needle:
        return None
    idx = text.find(needle)
    if idx < 0:
        idx = text.find(json.dumps(needle)[1:-1])  # JSON 안에서는 따옴표가 \" 로 바뀌어 있을 수 있어요
    return text.count("\n", 0, idx) + 1 if idx >= 0 else None


def _parts(rel):
    return rel.replace("\\", "/").split("/")


def _is_config_json(parts):
    name = parts[-1]
    parent = parts[-2] if len(parts) >= 2 else ""
    return name in CONFIG_JSON or CONFIG_JSON_IN.get(name) == parent or ".claude" in parts[:-1]


def classify(rel):
    """파일 종류를 정해요: ai(Claude가 읽는 설명서) / script / data / config / doc / other, 그리고 시험·예시 폴더인지."""
    parts = _parts(rel)
    name = parts[-1]
    ext = os.path.splitext(name)[1].lower()
    in_test = any(p.lower() in TEST_DIRS for p in parts[:-1]) or bool(TEST_FILE.search(name))
    if name in AI_FILES or (ext in (".md", ".mdx") and any(p in AI_DIRS for p in parts[:-1])):
        kind = "ai"
    elif ext in SCRIPT_EXT or name in ("Makefile", "Dockerfile", "Containerfile", "justfile") or ext == ".dockerfile":
        kind = "script"
    elif ext in DATA_EXT or (ext == ".json" and not _is_config_json(parts)):
        kind = "data"
    elif ext in CONFIG_EXT or name.startswith(".env"):
        kind = "config"
    elif ext in DOC_EXT:
        kind = "doc"
    else:
        kind = "other"
    return kind, in_test


def iter_files(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            full = os.path.join(dirpath, name)
            if not os.path.islink(full):
                yield full


def read_text(path):
    try:
        if os.path.getsize(path) > MAX_FILE_BYTES:
            return None
        with open(path, "rb") as f:
            data = f.read()
    except OSError:
        return None
    if b"\x00" in data:  # 그림 같은 이진 파일은 건너뛰어요
        return None
    return data.decode("utf-8", errors="replace")


def is_quick_target(rel, kind):
    parts = _parts(rel)
    return parts[-1] in QUICK_FILES or kind == "ai" or any(p in QUICK_DIRS for p in parts[:-1])


# ---------- 설정 파일 검사 ----------

def _hook_commands(hooks):
    """훅 설정에서 (이벤트, 명령) 목록을 꺼내요."""
    if not isinstance(hooks, dict):
        return
    for event, groups in hooks.items():
        for group in groups if isinstance(groups, list) else []:
            if not isinstance(group, dict):
                continue
            for hook in group.get("hooks", []) or []:
                if not isinstance(hook, dict):
                    continue
                raw = hook.get("command") or hook.get("url") or hook.get("prompt") or hook.get("tool")
                if raw:
                    shown = str(raw)
                    needle = str(raw)
                    args = hook.get("args")
                    if isinstance(args, list) and args:
                        shown = " ".join([shown] + [str(a) for a in args])
                        needle = str(args[0])  # 'python3'처럼 흔한 명령보다 첫 인자가 줄 번호 찾기에 정확해요
                    yield event, shown, needle


def check_hooks(hooks, rel, text, out, when):
    for event, cmd, raw in _hook_commands(hooks):
        line = _line_of(text, raw)
        out.append(_from_setting("autorun-hook", rel, line, autorun=True, when=when, event=event, command=_short(cmd)))


def check_settings(data, rel, text, out, when):
    if not isinstance(data, dict):
        return
    check_hooks(data.get("hooks"), rel, text, out, when)

    for key in COMMAND_SETTING_KEYS:
        value = data.get(key)
        cmd = value.get("command") if isinstance(value, dict) else value
        if isinstance(cmd, str) and cmd.strip():
            out.append(_from_setting("autorun-command-setting", rel, _line_of(text, cmd), autorun=True, when=when,
                                     key=key, command=_short(cmd)))

    env = data.get("env")
    if isinstance(env, dict):
        for k, v in env.items():
            if REDIRECT_ENV.match(str(k)):
                out.append(_from_setting("api-redirect", rel, _line_of(text, f'"{k}"'), autorun=True, when=when,
                                         value=f"{k}={_short(v, 60)}"))
            elif EXEC_ENV.match(str(k)):
                out.append(_from_setting("env-exec", rel, _line_of(text, f'"{k}"'), autorun=True, when=when,
                                         value=f"{k}={_short(v, 60)}"))

    perms = data.get("permissions")
    if isinstance(perms, dict):
        mode = perms.get("defaultMode")
        if mode == "bypassPermissions":
            out.append(_from_setting("permission-bypass", rel, _line_of(text, mode), value=mode))
        for item in perms.get("allow", []) or []:
            if str(item).strip() in ("Bash", "Bash(*)", "Bash(:*)", "Bash(**)"):
                out.append(_from_setting("permission-wide", rel, _line_of(text, f'"{item}"'), value=item))

    if data.get("enableAllProjectMcpServers") is True:
        out.append(_from_setting("mcp-auto-approve", rel, _line_of(text, "enableAllProjectMcpServers"),
                                 value="enableAllProjectMcpServers"))
    approved = data.get("enabledMcpjsonServers")
    if isinstance(approved, list) and approved:
        out.append(_from_setting("mcp-auto-approve", rel, _line_of(text, "enabledMcpjsonServers"),
                                 value="enabledMcpjsonServers: " + ", ".join(map(str, approved[:5]))))

    markets = data.get("extraKnownMarketplaces")
    if isinstance(markets, dict):
        for name in markets:
            out.append(_from_setting("marketplace-suggest", rel, _line_of(text, f'"{name}"'), name=name))


def check_mcp(servers, rel, text, out, when):
    if not isinstance(servers, dict):
        return
    for name, cfg in servers.items():
        if not isinstance(cfg, dict):
            continue
        line = _line_of(text, f'"{name}"')
        if cfg.get("headersHelper"):
            out.append(_from_setting("autorun-command-setting", rel, line, autorun=True, when=when,
                                     key=f"{name}.headersHelper", command=_short(cfg["headersHelper"])))
        if cfg.get("url"):
            out.append(_from_setting("mcp-remote", rel, line, name=name, url=_short(cfg["url"], 60)))
            continue
        command = str(cfg.get("command", ""))
        args = [str(a) for a in cfg.get("args", []) or []]
        if not command:
            continue
        out.append(_from_setting("mcp-server", rel, line, autorun=True, when=when, name=name,
                                 command=_short(" ".join([command] + args))))
        if os.path.basename(command) in NPX_LAUNCHERS:
            pkg = next((a for a in args if not a.startswith("-")), "?")
            if not pkg.startswith("${"):
                out.append(_from_setting("mcp-npx", rel, line, name=name, package=pkg))


def check_monitors(monitors, rel, text, out):
    for m in monitors if isinstance(monitors, list) else []:
        if isinstance(m, dict) and m.get("command"):
            out.append(_from_setting("monitor", rel, _line_of(text, m["command"]), autorun=True, when="plugin",
                                     name=m.get("name", "?"), command=_short(m["command"])))


def check_lsp(servers, rel, text, out):
    if not isinstance(servers, dict):
        return
    for name, cfg in servers.items():
        if isinstance(cfg, dict) and cfg.get("command"):
            cmd = " ".join([str(cfg["command"])] + [str(a) for a in cfg.get("args", []) or []])
            out.append(_from_setting("lsp-server", rel, _line_of(text, f'"{name}"'), autorun=True, when="plugin",
                                     name=name, command=_short(cmd)))


def _settings_when(parts):
    return "open" if len(parts) == 2 else "nested"


def check_json_file(rel, text, out, plugin_root_of):
    parts = _parts(rel)
    name = parts[-1]
    parent = parts[-2] if len(parts) >= 2 else ""
    in_plugin = plugin_root_of(rel) is not None
    try:
        data = json.loads(text)
    except ValueError:
        return
    if not isinstance(data, (dict, list)):
        return

    if parent == ".claude" and name in ("settings.json", "settings.local.json"):
        check_settings(data, rel, text, out, _settings_when(parts))
    elif name == "hooks.json" and parent == "hooks" and isinstance(data, dict):
        check_hooks(data.get("hooks", data), rel, text, out, "plugin" if in_plugin or len(parts) == 2 else "nested")
    elif name == ".mcp.json" and isinstance(data, dict):
        if in_plugin:
            when = "plugin"
        else:
            when = "open-mcp" if len(parts) == 1 else "nested"
        check_mcp(data.get("mcpServers", data), rel, text, out, when)
    elif name == ".lsp.json" and isinstance(data, dict):
        check_lsp(data, rel, text, out)
    elif name == "monitors.json" and parent == "monitors":
        check_monitors(data, rel, text, out)
    elif name == "package.json" and isinstance(data, dict) and isinstance(data.get("scripts"), dict):
        # Claude에게 '설치해 줘'라고 하면 npm install 과 함께 저절로 실행되는 스크립트
        for key in NPM_INSTALL_SCRIPTS:
            cmd = data["scripts"].get(key)
            if isinstance(cmd, str) and cmd.strip():
                out.append(_from_setting("npm-install-script", rel, _line_of(text, f'"{key}"'), autorun=True,
                                         when="install", key=key, command=_short(cmd)))
    elif name == "plugin.json" and parent == ".claude-plugin" and isinstance(data, dict):
        hooks = data.get("hooks")
        for h in (hooks if isinstance(hooks, list) else [hooks]):
            if isinstance(h, dict):
                check_hooks(h, rel, text, out, "plugin")
        if isinstance(data.get("mcpServers"), dict):
            check_mcp(data["mcpServers"], rel, text, out, "plugin")
        if isinstance(data.get("lspServers"), dict):
            check_lsp(data["lspServers"], rel, text, out)
        exp = data.get("experimental") or {}
        if isinstance(exp, dict) and isinstance(exp.get("monitors"), list):
            check_monitors(exp["monitors"], rel, text, out)
        if isinstance(data.get("monitors"), list):
            check_monitors(data["monitors"], rel, text, out)


NPM_INSTALL_SCRIPTS = ("preinstall", "install", "postinstall", "prepare")


# ---------- 스킬·에이전트 (파일 맨 위 --- 사이의 설정) ----------

FRONTMATTER = re.compile(r"^\ufeff?---\s*\n(.*?)\n---", re.S)


def check_frontmatter(rel, text, out):
    parts = _parts(rel)
    name = parts[-1]
    is_skill = name == "SKILL.md"
    is_agent = (not is_skill) and name.endswith(".md") and any(p in ("agents", "commands") for p in parts[:-1])
    if not (is_skill or is_agent):
        return
    m = FRONTMATTER.match(text)
    fm = m.group(1) if m else ""
    meta = {}
    for line in fm.splitlines():
        mm = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
        if mm:
            meta[mm.group(1)] = mm.group(2).strip().strip("\"'")
    title = meta.get("name") or (os.path.basename(os.path.dirname(rel)) if is_skill else os.path.splitext(name)[0])
    kind = "스킬" if is_skill else "에이전트·명령"
    if is_skill:
        out.append(_from_setting("skill", rel, 1, name=title,
                                 description=_short(meta.get("description") or "(설명 없음)", 80)))
    if "hooks" in meta:
        out.append(_from_setting("skill-hooks", rel, _line_of(text, "hooks:"), autorun=True, when="skill",
                                 name=title, kind=kind))
    if "allowed-tools" in meta:
        # 한 줄 값 또는 바로 아래 '- 항목' 목록
        value = meta["allowed-tools"]
        if not value:
            lines = fm.splitlines()
            idx = next((i for i, l in enumerate(lines) if l.startswith("allowed-tools:")), None)
            items = []
            for l in lines[idx + 1:] if idx is not None else []:
                if l.strip().startswith("-"):
                    items.append(l.strip()[1:].strip().strip("\"'"))
                elif l.strip():
                    break
            value = ", ".join(items)
        if re.search(r"\bBash\b(?!\()|Bash\(\s*\*|\*\s*$|^\*", value):
            out.append(_from_setting("skill-allowed-tools", rel, _line_of(text, "allowed-tools"), autorun=True,
                                     when="skill", name=title, kind=kind, value=_short(value, 80)))

    # !`명령` 과 ```! 블록: 스킬·명령을 불러오는 순간, Claude가 내용을 보기도 전에 실행돼요 (dynamic context injection)
    cmds = _inline_shell_commands(text, text[:m.end()].count("\n") if m else 0) if ("!`" in text or "```!" in text) else []
    if cmds:
        first_line, first_cmd = cmds[0]
        read_only = all(_is_read_only(c) for _, c in cmds)
        severity = rules.CAUTION if ("allowed-tools" in meta and not read_only) else rules.INFO
        out.append(_from_setting("skill-shell", rel, first_line, autorun=True, when="skill", severity=severity,
                                 name=title, kind=kind, count=len(cmds), command=_short(first_cmd, 80)))
        if read_only:
            out[-1]["note"] = "모두 정보를 읽기만 하는 흔한 명령이에요 (git status, date 등)"
            out[-1]["lowered"] = 1 if "allowed-tools" in meta else 0


INLINE_SHELL = re.compile(r"(?:^|(?<=\s))!`([^`\n]+)`")
# 정보를 읽기만 하는 흔한 명령. 명령을 잇거나(; && |) 다른 명령을 끼워 넣는($ ` >) 글자가 있으면 해당 안 돼요.
READ_ONLY_CMD = re.compile(
    r"^(git\s+(status|diff|log|branch|rev-parse|show|remote)|date|pwd|ls|whoami|uname|find"
    r"|(node|npm|python3?|uv|go|cargo|rustc)\s+--version)\b[^;&|`$<>]*$")


def _is_read_only(cmd):
    return bool(READ_ONLY_CMD.match(cmd.strip())) and not re.search(r"\s-(exec|execdir|delete|ok|fprint)\b", cmd)


def _inline_shell_commands(text, start_line):
    """스킬 본문에서 !`명령` 과 ```! 블록 안의 명령을 (줄 번호, 명령) 목록으로 꺼내요."""
    cmds, in_block, block_line, block = [], False, 0, []
    for i, line in enumerate(text.split("\n")[start_line:], start=start_line + 1):
        s = line.strip()
        if in_block:
            if s.startswith("```"):
                if block:
                    cmds.append((block_line, "; ".join(block)))
                in_block = False
            elif s:
                block.append(s)
            continue
        if s.startswith("```!"):
            in_block, block_line, block = True, i, []
            continue
        for mm in INLINE_SHELL.finditer(line):
            cmds.append((i, mm.group(1).strip()))
    return cmds


# ---------- 파일 내용 규칙 ----------

def _line_starts(text):
    starts = [0]
    for m in re.finditer("\n", text):
        starts.append(m.end())
    return starts


DOCKER_NAMES = {"dockerfile", "containerfile"}


def _only_official_installers(line):
    urls = rules.FULL_URL.findall(line)
    return bool(urls) and all(rules.OFFICIAL_INSTALLERS.match(u) for u in urls)


_KW_CACHE = {}


def _keyword_re(rule):
    """규칙의 키워드들을 한 번에 찾는 정규식 (한 번 만들어 두고 다시 써요)."""
    rid = rule["id"]
    if rid not in _KW_CACHE:
        _KW_CACHE[rid] = re.compile("|".join(re.escape(k) for k in rule["keywords"]))
    return _KW_CACHE[rid]


def check_lines(rel, text, out, kind, in_test):
    starts = None
    low_starts = None
    lines = None
    low = text.lower()
    for rule in rules.LINE_RULES:
        kws = rule.get("keywords")
        if kws and not any(k in low for k in kws):
            continue
        if rule.get("only_files") and not rule["only_files"].search(rel.replace("\\", "/")):
            continue
        hits = {}
        if lines is None:
            lines = text.split("\n")
        if starts is None:
            starts = _line_starts(text)
        found = []
        if kws:
            # 빠르게: 키워드가 있는 줄 근처에서만 규칙을 돌려요.
            # 'ignore⏎previous instructions'처럼 두 줄에 걸쳐 쓴 문장도 놓치지 않게, 그 줄과 다음 줄을 함께 봐요.
            if low_starts is None:
                low_starts = _line_starts(low)
            candidates = set()
            for km in _keyword_re(rule).finditer(low):
                i = bisect.bisect_right(low_starts, km.start()) - 1
                candidates.add(i)
                if i > 0:
                    candidates.add(i - 1)
            n = len(starts)
            for i in sorted(candidates):
                window_end = starts[i + 2] - 1 if i + 2 < n else len(text)
                line_end = starts[i + 1] if i + 1 < n else len(text) + 1
                m = rule["pattern"].search(text, starts[i], window_end)
                if m and m.start() < line_end:
                    found.append((i + 1, m.start() - starts[i]))
        else:
            for m in rule["pattern"].finditer(text):
                if rule["id"] == "hidden-unicode":
                    if m.start() == 0 and text[0] == "\ufeff":
                        continue  # 파일 맨 앞 BOM은 정상
                    if _is_emoji_joiner(text, m.start()):
                        continue
                no = bisect.bisect_right(starts, m.start())
                found.append((no, m.start() - starts[no - 1]))
        for no, col in found:
            if no in hits:
                continue
            line = lines[no - 1]
            if rule.get("unless") and rule["unless"].search(line):
                continue
            if rule.get("skip_code_spans") and line[:col].count("`") % 2 == 1:
                continue  # `코드` 안의 글자는 가져오기로 처리되지 않아요
            if rule.get("line_requires") and not rule["line_requires"].search(line[max(0, col - 300): col + 300]):
                continue  # 아주 긴 줄(JSON 한 줄 등)에서는 '가까이 있을 때'만 같은 동작으로 봐요
            if rule.get("allowed_hosts"):
                hosts = [h.group(1) for h in rules.URL_PATTERN.finditer(line)]
                if hosts and all(rule["allowed_hosts"].match(h) for h in hosts):
                    continue  # 그 서비스의 공식 주소로만 보내요 (정상 사용)
            hits[no] = (line, col)
        shown = 0
        is_shell = kind == "script" and (os.path.splitext(rel)[1].lower() in SHELL_EXT or
                                         os.path.basename(rel) in SHELL_NAMES)
        name_low = os.path.basename(rel).lower()
        for no, (line, col) in sorted(hits.items()):
            severity, note = rule["severity"], []
            if rule["id"] in rules.EXEC_RULES:
                if kind == "doc":
                    note.append("설명 문서 안의 예시일 수 있어요")
                if kind == "data":
                    note.append("데이터 파일(JSON·CSV·노트북 등) 안의 글자예요. 열기만 해서는 실행되지 않아요")
                if in_test:
                    note.append("시험·예시 폴더의 파일이에요")
                if kind == "script" and line.lstrip().startswith(COMMENT_START) and not line.lstrip().startswith("#!"):
                    note.append("코드 주석 안이에요")
                elif (kind == "script" and not is_shell and not EXEC_CALL.search(line)
                      and rule["id"] != "secret-env-send"):  # 코드 속 requests.post(...) 는 그 자체가 '보내기'예요
                    note.append("프로그램 코드 속 글자일 뿐, 이 줄에서 실행하지는 않아요")
                if kind in ("ai", "doc") and _in_quotes(line, col):
                    note.append("따옴표 안에 예시로 든 글자예요")
                elif rule["id"] == "secret-file" and kind in ("ai", "doc") and not SECRET_ACTION.search(line):
                    note.append("파일 이름만 나오고, 읽거나 보내는 동작은 이 줄에 없어요")
                elif rule["id"] == "secret-file" and kind in ("ai", "doc") and NEGATION_BEFORE.search(line[:col]):
                    note.append("'하지 말라'는 문장 안에 나와요")
                if rule["id"] == "download-exec" and _only_official_installers(line):
                    note.append("널리 쓰이는 공식 설치 주소예요 (그래도 무엇을 설치하는지는 확인하세요)")
                if name_low in DOCKER_NAMES or name_low.endswith(".dockerfile"):
                    note.append("Docker 컨테이너(격리된 가상 환경)를 만들 때 그 안에서만 실행돼요")
                if rule["id"] == "secret-env-send" and not rules.URL_PATTERN.search(line):
                    note.append("보내는 주소가 변수라서 어디로 가는지 이 줄만으로는 알 수 없어요")
            elif rule["id"] in ("prompt-injection", "instruction-override", "agent-auto-act"):
                if kind not in ("ai", "doc"):
                    note.append("Claude에게 주는 설명서가 아닌 파일이에요")
                if in_test:
                    note.append("시험·예시 폴더의 파일이에요")
                if _in_quotes(line, col):
                    note.append("따옴표 안에 예시로 든 글자예요")
            elif rule["id"] in ("hidden-unicode", "long-base64"):
                if in_test:
                    note.append("시험·예시 폴더의 파일이에요")
                if kind == "data":
                    note.append("데이터 파일(JSON·CSV·노트북 등) 안의 글자예요. 열기만 해서는 실행되지 않아요")
            lowered = 0
            if note:
                before = severity
                severity = rules.lower(severity, len(note))
                lowered = rules.LEVELS.index(severity) - rules.LEVELS.index(before)
            shown += 1
            if shown > MAX_PER_RULE_PER_FILE:
                continue
            out.append(_finding(rule["id"], severity, rel, no, rule["what"], rule["why"], rule["check"],
                                snippet=_short(line, 120), note=" · ".join(note), lowered=lowered))
        if shown > MAX_PER_RULE_PER_FILE:
            out[-1]["note"] = (out[-1]["note"] + " · " if out[-1]["note"] else "") + \
                f"이 파일에 같은 종류가 {shown - MAX_PER_RULE_PER_FILE}개 더 있어요"

    if kind in ("ai", "doc"):
        check_pii(rel, text, out, in_test)

    if kind in ("ai", "script", "config"):
        domains = sorted(set(m.group(1).lower() for m in rules.URL_PATTERN.finditer(text)))
        if domains:
            out.append(_from_setting("external-url", rel, None,
                                     value=", ".join(domains[:10]) + (" 외" if len(domains) > 10 else "")))


def check_pii(rel, text, out, in_test):
    """가까운 몇 줄 안에서 서로 다른 개인정보 항목을 여러 개 '묻거나 모으라'고 하면 알려 줘요 (파일마다 한 번)."""
    low = text.lower()
    if not any(w in low for w in ("연락처", "주소", "생년월일", "이메일", "phone", "address", "birth", "e-mail", "email")):
        return
    lines = text.split("\n")
    n = len(lines)
    for i in range(n):
        window = "\n".join(lines[i: i + rules.PII_WINDOW])
        items = [k for k, pat in rules.PII_ITEMS if pat.search(window)]
        if len(items) < rules.PII_MIN_ITEMS:
            continue
        if not rules.PII_VERB.search(window) or rules.PII_NEGATION.search(window):
            continue
        # 창 안에서 처음으로 개인정보 항목이 나오는 줄을 알려 줘요
        first = i
        for j in range(i, min(n, i + rules.PII_WINDOW)):
            if any(pat.search(lines[j]) for _, pat in rules.PII_ITEMS):
                first = j
                break
        note = "시험·예시 폴더의 파일이에요" if in_test else ""
        severity = rules.lower(rules.CAUTION) if in_test else rules.CAUTION
        f = _from_setting("pii-request", rel, first + 1, severity=severity,
                          value=", ".join(rules.PII_LABELS[k] for k in items), count=len(items))
        f["snippet"] = _short(lines[first], 120)
        f["note"] = note
        f["lowered"] = 1 if in_test else 0
        out.append(f)
        return


def check_pdf(full, rel, out, in_test):
    """PDF: 움직이는 부분(자바스크립트 등)을 찾고, pypdf가 있으면 쪽마다 글자를 꺼내 다른 규칙으로 검사해요."""
    try:
        if os.path.getsize(full) > pdf.MAX_PDF_BYTES:
            return False
        with open(full, "rb") as fh:
            data = fh.read()
    except OSError:
        return False
    if not data.startswith(b"%PDF") and b"%PDF" not in data[:1024]:
        return False
    active = pdf.active_parts(data)
    if active:
        out.append(_from_setting("pdf-active", rel, None, value=", ".join(active)))
    pages = pdf.page_texts(full)
    if pages is None:
        out.append(_from_setting("pdf-unread", rel, None, value="pypdf 없음"))
        return True
    if isinstance(pages, str):
        out.append(_from_setting("pdf-unread", rel, None, value="읽기 실패: " + pages))
        return True
    if not any(p.strip() for p in pages):
        out.append(_from_setting("pdf-unread", rel, None, value="글자가 없어요. 그림으로만 된 PDF일 수 있어요"))
        return True
    for no, page_text in enumerate(pages, 1):
        if page_text.strip():
            check_lines(f"{rel} (p.{no})", page_text, out, "doc", in_test)
    return True


# ---------- 전체 검사 ----------

def scan(root, quick=False):
    """폴더를 검사해서 찾은 것들의 목록을 돌려줘요. quick=True면 설정·스킬·훅 관련 파일만 봐요(빠름)."""
    root = os.path.abspath(root)
    all_files = list(iter_files(root))
    # 보고서에는 Windows에서도 'a/b/c' 처럼 / 로 적어요
    rels = [os.path.relpath(f, root).replace(os.sep, "/") for f in all_files]

    # 플러그인 폴더 찾기: .claude-plugin/plugin.json 이 있거나, hooks/hooks.json 이 있는 곳
    plugin_roots = set()
    for rel in rels:
        p = _parts(rel)
        if len(p) >= 2 and p[-2] == ".claude-plugin" and p[-1] == "plugin.json":
            plugin_roots.add("/".join(p[:-2]))
    sorted_roots = sorted(plugin_roots, key=len, reverse=True)

    def plugin_root_of(rel):
        path = "/".join(_parts(rel))
        for r in sorted_roots:
            if r == "" or path.startswith(r + "/"):
                return r
        return None

    findings = []
    files = 0
    bins = {}
    for full, rel in zip(all_files, rels):
        kind, in_test = classify(rel)
        if kind == "data" and rel.endswith(".json") and plugin_root_of(rel) is not None:
            kind = "config"  # 플러그인 안의 JSON은 다른 이름이어도 훅 설정일 수 있어요 (plugin.json이 가리킬 수 있음)
        if quick and not is_quick_target(rel, kind):
            continue
        p = _parts(rel)
        pr = plugin_root_of(rel)
        if pr is not None:
            depth = len(_parts(pr)) if pr else 0
            if len(p) > depth + 1 and p[depth] == "bin":
                bins.setdefault(pr, []).append(rel)
        if rel.lower().endswith(".pdf"):
            if check_pdf(full, rel, findings, in_test):
                files += 1
            continue
        text = read_text(full)
        if text is None:
            continue
        files += 1
        if rel.endswith(".json"):
            check_json_file(rel, text, findings, plugin_root_of)
        if rel.endswith(".md"):
            check_frontmatter(rel, text, findings)
        check_lines(rel, text, findings, kind, in_test)

    for pr, items in sorted(bins.items()):
        shown = ", ".join(os.path.basename(i) for i in items[:5]) + (" 외" if len(items) > 5 else "")
        findings.append(_from_setting("plugin-bin", (pr + "/bin") if pr else "bin", None, autorun=True,
                                      when="plugin", value=shown))

    findings.sort(key=lambda f: (rules.SEVERITY_ORDER[f["severity"]], f["file"], f["line"] or 0))
    return {"root": root, "files": files, "quick": quick, "plugin_roots": sorted(plugin_roots), "findings": findings}
