"""--lang en (영어 보고서) 시험: 번역이 빠진 곳이 없는지, 한국어 기본 출력은 그대로인지."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from repo_peek import en, report, rules, scanner

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "plugin")
SAMPLES = os.path.join(HERE, "..", "samples")
HANGUL = re.compile(r"[가-힣]")


class EnglishTest(unittest.TestCase):
    def test_every_rule_has_english(self):
        ids = {r["id"] for r in rules.LINE_RULES} | set(rules.SETTING_TEXT)
        self.assertEqual(sorted(ids - set(en.RULES)), [])

    def test_every_note_has_english(self):
        with open(os.path.join(PLUGIN, "repo_peek", "scanner.py"), encoding="utf-8") as f:
            notes = re.findall(r'note\.append\("([^"]+)"\)', f.read())
        self.assertTrue(notes)
        self.assertEqual([n for n in notes if n not in en.NOTES], [])

    def test_english_report_has_no_korean_template_text(self):
        for name in sorted(os.listdir(SAMPLES)):
            path = os.path.join(SAMPLES, name)
            if not os.path.isdir(path):
                continue
            text = report.render(scanner.scan(path), lang="en")
            for line in text.splitlines():
                # 파일 안의 글(내용 줄, 스킬 설명)은 원문 그대로라 한국어가 있을 수 있어요
                if line.startswith("  Content:") or "Description:" in line:
                    continue
                self.assertIsNone(HANGUL.search(line), f"{name}: {line}")

    def test_english_json_uses_english_severity(self):
        data = report.to_json_ready(scanner.scan(os.path.join(SAMPLES, "bad-hooks")), "en")
        self.assertTrue(data["findings"])
        self.assertEqual({f["severity"] for f in data["findings"]} - {"danger", "caution", "info"}, set())

    def test_korean_is_default_and_untouched(self):
        result = scanner.scan(os.path.join(SAMPLES, "bad-hooks"))
        self.assertIn("한 줄 판단: 위험", report.render(result))
        self.assertEqual(result["findings"][0]["severity"] in (rules.DANGER, rules.CAUTION, rules.INFO), True)

    def test_hook_message_in_english(self):
        data = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, data)
        env = dict(os.environ, CLAUDE_PLUGIN_DATA=data, REPO_PEEK_LANG="en")
        payload = json.dumps({"cwd": os.path.join(SAMPLES, "try-me"), "hook_event_name": "SessionStart",
                              "source": "startup"})
        p = subprocess.run([sys.executable, os.path.join(PLUGIN, "hooks", "on_start.py")], input=payload,
                           capture_output=True, text=True, env=env, timeout=60)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertTrue(json.loads(p.stdout)["systemMessage"].startswith("[repo-peek] This folder"))


if __name__ == "__main__":
    unittest.main()
