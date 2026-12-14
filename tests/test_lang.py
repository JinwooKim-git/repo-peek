"""Report language tests: English text is complete, Korean output is unchanged, and the language is picked automatically."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from repo_peek import en, lang, report, rules, scanner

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


class DetectTest(unittest.TestCase):
    def test_env_override_wins(self):
        self.assertEqual(lang.detect({"REPO_PEEK_LANG": "ko", "LANG": "en_US.UTF-8"}), "ko")
        self.assertEqual(lang.detect({"REPO_PEEK_LANG": "en", "LANG": "ko_KR.UTF-8"}), "en")

    def test_locale_variables(self):
        self.assertEqual(lang.detect({"LANG": "ko_KR.UTF-8"}), "ko")
        self.assertEqual(lang.detect({"LC_ALL": "en_US.UTF-8", "LANG": "ko_KR.UTF-8"}), "en")
        self.assertEqual(lang.detect({"LANG": "fr_FR.UTF-8"}), "en")

    def test_system_locale_fallback(self):
        self.assertEqual(lang.detect({}, system_locale="Korean_Korea"), "ko")
        self.assertEqual(lang.detect({}, system_locale="ko_KR"), "ko")
        self.assertEqual(lang.detect({}, system_locale="de_DE"), "en")
        self.assertEqual(lang.detect({}, system_locale=""), "en")

    def test_cli_follows_detected_language(self):
        env = dict(os.environ, REPO_PEEK_LANG="", LC_ALL="", LC_MESSAGES="", LANGUAGE="", LANG="en_US.UTF-8")
        p = subprocess.run([sys.executable, os.path.join(PLUGIN, "peek.py"), os.path.join(SAMPLES, "bad-hooks")],
                           capture_output=True, text=True, encoding="utf-8", env=env, timeout=60)
        self.assertIsNone(HANGUL.search(p.stdout.split("Content:")[0]), p.stdout[:300])
        env["LANG"] = "ko_KR.UTF-8"
        p = subprocess.run([sys.executable, os.path.join(PLUGIN, "peek.py"), os.path.join(SAMPLES, "bad-hooks")],
                           capture_output=True, text=True, encoding="utf-8", env=env, timeout=60)
        self.assertIn("한 줄 판단", p.stdout)


if __name__ == "__main__":
    unittest.main()
