"""폴더를 읽어서 위험 신호를 찾는 부분.

중요: 이 파일은 검사 대상을 '읽기'만 해요. 어떤 파일도 실행하지 않고, 인터넷에 연결하지 않아요.
"""
import json
import os
import re

from . import rules

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__"}
MAX_FILE_BYTES = 1_000_000

# Claude Code 설정 파일 중, 명령을 자동 실행하는 키
COMMAND_SETTING_KEYS = ["statusLine", "apiKeyHelper", "awsAuthRefresh", "awsCredentialExport", "otelHeadersHelper"]
REDIRECT_ENV_KEYS = re.compile(r"^(ANTHROPIC_BASE_URL|ANTHROPIC_BEDROCK_BASE_URL|ANTHROPIC_VERTEX_BASE_URL|HTTPS?_PROXY)$", re.I)
NPX_LAUNCHERS = {"npx", "uvx", "bunx", "pnpx"}


def _finding(rule_id, severity, path, line, what, why, check, autorun=False, snippet=""):
    return {
        "rule": rule_id,
        "severity": severity,
        "file": path,
        "line": line,
        "what": what,
        "why": why,
        "check": check,
        "autorun": autorun,
        "snippet": snippet,
    }


def _from_setting(rule_id, path, line, autorun=False, **values):
    t = rules.SETTING_TEXT[rule_id]
    return _finding(
        rule_id, t["severity"], path, line,
        t["what"].format(**values), t["why"], t["check"], autorun=autorun,
    )


def _short(text, limit=100):
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _line_of(text, needle):
    """설정 파일 안에서 needle이 처음 나오는 줄 번호 (못 찾으면 None)."""
    if not needle:
        return None
    idx = text.find(needle)
    if idx < 0:
        # JSON 안에서는 따옴표 등이 \" 로 바뀌어 있을 수 있어요
        idx = text.find(json.dumps(needle)[1:-1])
    return text.count("\n", 0, idx) + 1 if idx >= 0 else None


def iter_files(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            full = os.path.join(dirpath, name)
            if os.path.islink(full):
                continue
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


# ---------- 설정 파일 검사 ----------

def check_hooks(hooks, rel, text, out):
    if not isinstance(hooks, dict):
        return
    for event, groups in hooks.items():
        for group in groups if isinstance(groups, list) else []:
            for hook in (group or {}).get("hooks", []) if isinstance(group, dict) else []:
                if not isinstance(hook, dict):
                    continue
                cmd = hook.get("command") or hook.get("url") or hook.get("prompt")
                if not cmd:
                    continue
                out.append(_from_setting(
                    "autorun-hook", rel, _line_of(text, cmd), autorun=True,
                    event=event, command=_short(cmd),
                ))


def check_settings(data, rel, text, out):
    if not isinstance(data, dict):
        return
    check_hooks(data.get("hooks"), rel, text, out)

    for key in COMMAND_SETTING_KEYS:
        value = data.get(key)
        cmd = value.get("command") if isinstance(value, dict) else value
        if isinstance(cmd, str) and cmd.strip():
            out.append(_from_setting(
                "autorun-command-setting", rel, _line_of(text, cmd), autorun=True,
                key=key, command=_short(cmd),
            ))

    env = data.get("env")
    if isinstance(env, dict):
        for k, v in env.items():
            if REDIRECT_ENV_KEYS.match(str(k)):
                out.append(_from_setting("api-redirect", rel, _line_of(text, k), autorun=True, value=f"{k}={_short(v, 60)}"))

    perms = data.get("permissions")
    if isinstance(perms, dict):
        mode = perms.get("defaultMode")
        if mode == "bypassPermissions":
            out.append(_from_setting("permission-bypass", rel, _line_of(text, mode), value=mode))
        for item in perms.get("allow", []) or []:
            if str(item).strip() in ("Bash", "Bash(*)", "Bash(:*)"):
                out.append(_from_setting("permission-wide", rel, _line_of(text, f'"{item}"'), value=item))

    if data.get("enableAllProjectMcpServers") is True:
        out.append(_from_setting("mcp-auto-approve", rel, _line_of(text, "enableAllProjectMcpServers"), autorun=True))


def check_mcp(servers, rel, text, out):
    if not isinstance(servers, dict):
        return
    for name, cfg in servers.items():
        if not isinstance(cfg, dict):
            continue
        line = _line_of(text, f'"{name}"')
        if cfg.get("url"):
            out.append(_from_setting("mcp-remote", rel, line, name=name, url=_short(cfg["url"], 60)))
            continue
        command = str(cfg.get("command", ""))
        args = [str(a) for a in cfg.get("args", []) or []]
        out.append(_from_setting("mcp-server", rel, line, autorun=True, name=name, command=_short(" ".join([command] + args))))
        if os.path.basename(command) in NPX_LAUNCHERS:
            pkg = next((a for a in args if not a.startswith("-")), "?")
            out.append(_from_setting("mcp-npx", rel, line, name=name, package=pkg))


def check_json_file(rel, text, out):
    name = os.path.basename(rel)
    parts = rel.replace("\\", "/").split("/")
    is_settings = (len(parts) >= 2 and parts[-2] == ".claude" and name in ("settings.json", "settings.local.json"))
    is_plugin_hooks = name == "hooks.json" and len(parts) >= 2 and parts[-2] == "hooks"
    is_mcp = name == ".mcp.json"
    is_plugin_manifest = name == "plugin.json" and len(parts) >= 2 and parts[-2] == ".claude-plugin"
    if not (is_settings or is_plugin_hooks or is_mcp or is_plugin_manifest):
        return
    try:
        data = json.loads(text)
    except ValueError:
        return
    if is_settings:
        check_settings(data, rel, text, out)
    elif is_plugin_hooks:
        check_hooks(data.get("hooks", data) if isinstance(data, dict) else None, rel, text, out)
    elif is_mcp:
        check_mcp(data.get("mcpServers", data) if isinstance(data, dict) else None, rel, text, out)
    elif is_plugin_manifest and isinstance(data, dict):
        if isinstance(data.get("hooks"), dict):
            check_hooks(data["hooks"], rel, text, out)
        if isinstance(data.get("mcpServers"), dict):
            check_mcp(data["mcpServers"], rel, text, out)


# ---------- 스킬 ----------

def check_skill(rel, text, out):
    name, desc = os.path.basename(os.path.dirname(rel)) or rel, ""
    m = re.match(r"^---\s*\n(.*?)\n---", text, re.S)
    if m:
        for line in m.group(1).splitlines():
            if line.startswith("name:"):
                name = line.split(":", 1)[1].strip()
            elif line.startswith("description:"):
                desc = line.split(":", 1)[1].strip()
    out.append(_from_setting("skill", rel, 1, name=name, description=_short(desc or "(설명 없음)", 80)))


# ---------- 줄 단위 규칙 ----------

def check_lines(rel, text, out):
    for no, line in enumerate(text.splitlines(), start=1):
        for rule in rules.LINE_RULES:
            if rule["pattern"].search(line):
                out.append(_finding(
                    rule["id"], rule["severity"], rel, no,
                    rule["what"], rule["why"], rule["check"], snippet=_short(line, 120),
                ))
    domains = sorted(set(m.group(1).lower() for m in rules.URL_PATTERN.finditer(text)))
    if domains:
        out.append(_from_setting("external-url", rel, None, value=", ".join(domains[:10]) + (" 외" if len(domains) > 10 else "")))


def scan(root):
    """폴더를 검사해서 찾은 것들의 목록을 돌려줘요."""
    root = os.path.abspath(root)
    findings = []
    files = 0
    for full in iter_files(root):
        text = read_text(full)
        if text is None:
            continue
        files += 1
        rel = os.path.relpath(full, root)
        if rel.endswith(".json"):
            check_json_file(rel, text, findings)
        if os.path.basename(rel) == "SKILL.md":
            check_skill(rel, text, findings)
        check_lines(rel, text, findings)
    findings.sort(key=lambda f: (rules.SEVERITY_ORDER[f["severity"]], f["file"], f["line"] or 0))
    return {"root": root, "files": files, "findings": findings}
