"""스킬판(lite/) 시험: Claude 플러그인 목록 규칙에 맞는지 확인해요.

검증되지 않은 조직은 Markdown·텍스트·JSON·이미지 파일만 낼 수 있고, 훅과 스크립트는 낼 수 없어요.
또 위험한 명령이나 토큰 변수 이름이 글자 그대로 있으면 '거절 예정'이 될 수 있어서 말로만 설명해요.
"""
import json
import os
import re
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
LITE = os.path.join(ROOT, "lite")
sys.path.insert(0, os.path.join(ROOT, "plugin"))

from repo_peek import scanner  # noqa: E402

ALLOWED_EXT = {".md", ".json", ".txt", ".png"}
ALLOWED_NAMES = {"LICENSE"}


def lite_files():
    out = []
    for base, _dirs, files in os.walk(LITE):
        for name in files:
            out.append(os.path.join(base, name))
    return sorted(out)


def text_files():
    return [p for p in lite_files() if not p.endswith(".png")]


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


class LiteLayoutTest(unittest.TestCase):
    def test_only_allowed_file_types(self):
        for p in lite_files():
            name = os.path.basename(p)
            ext = os.path.splitext(name)[1].lower()
            self.assertTrue(ext in ALLOWED_EXT or name in ALLOWED_NAMES, p)

    def test_no_hooks_or_servers(self):
        for p in lite_files():
            rel = os.path.relpath(p, LITE).replace(os.sep, "/")
            self.assertNotIn(rel.split("/")[0], ("hooks", "bin", "commands", "agents"), rel)
            self.assertNotIn(os.path.basename(p), (".mcp.json", ".lsp.json", "hooks.json"), rel)
        manifest = json.loads(read(os.path.join(LITE, ".claude-plugin", "plugin.json")))
        for key in ("hooks", "mcpServers", "lspServers", "monitors"):
            self.assertNotIn(key, manifest)

    def test_manifest(self):
        m = json.loads(read(os.path.join(LITE, ".claude-plugin", "plugin.json")))
        self.assertRegex(m["name"], r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$")
        self.assertTrue(m["displayName"].isascii(), "표시 이름은 한 가지 글자 체계로")
        self.assertTrue(m["author"]["name"].isascii())
        self.assertEqual(m["license"], "MIT")
        for key in ("description", "version"):
            self.assertTrue(m.get(key))

    def test_icon_is_square_png_in_range(self):
        m = json.loads(read(os.path.join(LITE, ".claude-plugin", "plugin.json")))
        path = os.path.join(LITE, m["icon"])
        with open(path, "rb") as f:
            head = f.read(24)
        self.assertEqual(head[:8], b"\x89PNG\r\n\x1a\n")
        width, height = struct.unpack(">II", head[16:24])
        self.assertEqual(width, height)
        self.assertTrue(512 <= width <= 2048)
        self.assertLess(os.path.getsize(path), 2 * 1024 * 1024)

    def test_readme_has_40_words_outside_code(self):
        text = re.sub(r"```.*?```", "", read(os.path.join(LITE, "README.md")), flags=re.S)
        self.assertGreaterEqual(len(text.split()), 40)
        self.assertTrue(os.path.isfile(os.path.join(LITE, "LICENSE")))

    def test_skill_front_matter(self):
        text = read(os.path.join(LITE, "skills", "check", "SKILL.md"))
        m = re.match(r"---\n(.*?)\n---\n", text, re.S)
        self.assertIsNotNone(m)
        fields = dict(line.split(":", 1) for line in m.group(1).splitlines() if ":" in line)
        self.assertEqual(fields["name"].strip(), "check")
        self.assertGreater(len(fields["description"].strip()), 40)

    def test_marketplace_lists_lite(self):
        market = json.loads(read(os.path.join(ROOT, ".claude-plugin", "marketplace.json")))
        sources = {p["name"]: p["source"] for p in market["plugins"]}
        self.assertEqual(sources.get("repo-peek-lite"), "./lite")


# 파이썬 검사기의 규칙마다, 스킬판 안내문에서 그 내용을 다루는 말
RULE_KEYWORDS = {
    "download-exec": "Fetch and run", "upload-file": "Upload a file", "reverse-shell": "Remote shell",
    "secret-file": "Secret files", "secret-env-send": "Secret values sent out", "base64-exec": "Hidden commands",
    "destructive": "Large deletes", "prompt-injection": "Hidden orders for the AI", "outside-import": "to pull in a file",
    "long-base64": "Long encoded text", "hidden-unicode": "Invisible characters",
    "autorun-hook": "hooks: commands tied to events", "autorun-command-setting": "the API key helper",
    "monitor": "monitors", "api-redirect": "base URL or proxy", "env-exec": "load extra code into every program",
    "permission-bypass": "default mode that bypasses", "permission-wide": "allow rules",
    "mcp-auto-approve": "approve all project MCP servers", "marketplace-suggest": "Extra plugin marketplaces",
    "mcp-server": "project MCP server list", "mcp-npx": "package launcher", "mcp-remote": "remote address",
    "lsp-server": "language servers", "plugin-bin": "bin folder", "skill": "Skill instruction files",
    "skill-hooks": "hooks in the front matter", "skill-allowed-tools": "list of allowed tools",
    "skill-shell": "exclamation mark", "npm-install-script": "JavaScript package manifest",
    "external-url": "Outside addresses",
    "instruction-override": "Instructions that override the AI", "agent-auto-act": "Acting without asking",
    "pii-request": "Bulk personal data requests", "pdf-active": "Active PDF parts", "tracking-beacon": "Visit counters",
    "pdf-unread": "Unread PDFs",
}


class LiteCoverageTest(unittest.TestCase):
    def test_every_scanner_rule_is_covered_by_the_skill(self):
        from repo_peek import en
        self.assertEqual(set(en.RULES), set(RULE_KEYWORDS), "검사기 규칙이 바뀌면 스킬판 안내문도 같이 고쳐 주세요")
        skill = read(os.path.join(LITE, "skills", "check", "SKILL.md"))
        for rule, keyword in RULE_KEYWORDS.items():
            self.assertIn(keyword, skill, rule)


class LiteRealSkillTest(unittest.TestCase):
    """실제 스킬 저장소 3곳을 검사해 보고 고친 내용(0.1.3)이 안내문에서 빠지지 않게 지켜요."""

    def test_lessons_from_real_skills_stay(self):
        skill = read(os.path.join(LITE, "skills", "check", "SKILL.md"))
        for phrase in (
            "| Strong steering |",
            "| Adds other software |",
            "A picture or font loaded from the maker's own site",
            "Do not lower orders aimed at the AI because they sit in a comment",
            "Do not report text that only talks about a signal",
            "count that line as one Note",
            "another AI coding tool",
        ):
            self.assertIn(phrase, skill)


class LiteTextTest(unittest.TestCase):
    """위험한 명령과 비밀 값은 '말로' 설명하고, 글자 그대로 적지 않아요."""

    PATTERNS = {
        "shebang": re.compile(r"^#!", re.M),
        "load-time shell": re.compile(r"!`|```!"),
        "env reference": re.compile(r"\$\{?[A-Z][A-Z0-9_]{2,}"),
        "download tool": re.compile(r"\b(curl|wget|iwr|Invoke-WebRequest)\b", re.I),
        "pipe to shell": re.compile(r"\|\s*(?:ba|z)?sh\b"),
        "long encoded text": re.compile(r"[A-Za-z0-9+/=]{60,}"),
        "home path": re.compile(r"~/"),
        # 플러그인 목록 자동 심사가 '명령어·웹 주소가 있는 파일'로 거절해서(2026-12) 말로만 적어요
        "web address": re.compile(r"https?://|www\.", re.I),
        "slash command": re.compile(r"(?:^|[\s`(])/[a-z][a-z0-9-]*(?::[a-z0-9-]+)?\b(?![./])", re.M),
        "package tool": re.compile(r"\b(npx|uvx|npm|pnpm|yarn|pip|pipx|brew|rustup)\b"),
        # 심사 상세 사유(2026-12-14): 단어로 걸러서, 설정·에이전트 파일 이름, 훅 이름, 옵션도 말로만 적어요
        "install or download word": re.compile(r"install|download", re.I),
        "settings or agent file name": re.compile(
            r"[\w.-]+\.json\b|\bCLAUDE(\.local)?\.md|\bAGENTS\.md|\bSKILL\.md|\.env\b|credentials", re.I),
        "hook event name": re.compile(
            r"SessionStart|SessionEnd|UserPromptSubmit|PreToolUse|PostToolUse|SubagentStop|PreCompact|Notification\b"),
        "setting or variable name": re.compile(
            r"\b[A-Z][A-Z0-9]*_[A-Z0-9_]+\b|\b(apiKeyHelper|statusLine|defaultMode|allowed-tools|"
            r"enableAllProjectMcpServers|enabledMcpjsonServers|extraKnownMarketplaces|mcpServers|lspServers)\b"),
        "command-line option": re.compile(r"(?<![\w-])--[a-zA-Z][\w-]*"),
        "template or character code": re.compile(r"\$\{|\$[A-Za-z_]|&#\w+;|&[a-z]+;"),
        "address-like code": re.compile(r"\b(window|document|location)\.[a-z]", re.I),
        "bare link": re.compile(r"<[a-z]+:[^>]*>|\]\([^)]*\s[^)]*\)"),
    }

    def test_readme_has_no_setup_steps(self):
        # 2026-12-14 심사: README.md (install)로 거절. 설치·추가 안내는 플러그인 목록이 대신 보여 줘요
        text = read(os.path.join(LITE, "README.md"))
        m = re.search(r"install|setup|set up|getting it|add(ing)? it|설치|추가", text, re.I)
        self.assertIsNone(m, m and m.group(0))

    def test_manifest_has_no_links(self):
        m = json.loads(read(os.path.join(LITE, ".claude-plugin", "plugin.json")))
        for key in ("homepage", "repository"):
            self.assertNotIn(key, m)

    def test_no_literal_risky_text(self):
        for p in text_files():
            text = read(p)
            for label, pattern in self.PATTERNS.items():
                m = pattern.search(text)
                self.assertIsNone(m, f"{os.path.relpath(p, ROOT)}: {label}: {m and m.group(0)!r}")

    def test_repo_peek_finds_nothing_risky(self):
        result = scanner.scan(LITE)
        bad = [f for f in result["findings"] if f["severity"] in ("위험", "주의")]
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
