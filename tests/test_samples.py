"""가짜 샘플 저장소로 검사기가 정답지대로 찾는지 확인하는 시험."""
import json
import os
import unittest

from repo_peek import scanner

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = os.path.join(HERE, "..", "samples")
EXPECTED = os.path.join(HERE, "expected")


class SampleTest(unittest.TestCase):
    def check(self, name):
        with open(os.path.join(EXPECTED, name + ".json"), encoding="utf-8") as f:
            exp = json.load(f)
        result = scanner.scan(os.path.join(SAMPLES, name))
        found = {f["rule"] for f in result["findings"]}
        missing = set(exp.get("must_find", [])) - found
        self.assertFalse(missing, f"{name}: 못 찾은 규칙 {sorted(missing)}")
        bad = [f for f in result["findings"] if f["severity"] in exp.get("must_not_severity", [])]
        self.assertFalse(bad, f"{name}: 나오면 안 되는 판정 {[(b['rule'], b['file']) for b in bad]}")

    def test_safe_repo(self):
        self.check("safe-repo")

    def test_bad_hooks(self):
        self.check("bad-hooks")

    def test_bad_mcp(self):
        self.check("bad-mcp")

    def test_bad_skill(self):
        self.check("bad-skill")

    def test_bad_plugin(self):
        self.check("bad-plugin")

    def test_bad_ai_guide(self):
        self.check("bad-ai-guide")

    def test_try_me(self):
        self.check("try-me")


if __name__ == "__main__":
    unittest.main()
