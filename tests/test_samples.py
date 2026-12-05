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


class FalseAlarmTest(unittest.TestCase):
    """평범한 문장에서 위험/주의가 잘못 나오지 않는지 확인해요."""

    def test_plain_text(self):
        import tempfile
        text = (
            "# 설치 방법\n"
            "pip install requests 를 실행하세요.\n"
            "쿠키(Cookies)와 세션에 대한 설명입니다.\n"
            "rm -rf ./build 로 빌드 폴더를 지워요.\n"
            "curl https://api.example.com/v1/items 로 목록을 받아요.\n"
            "환경 변수는 .env 파일에 적어요.\n"
        )
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "README.md"), "w", encoding="utf-8") as f:
                f.write(text)
            result = scanner.scan(d)
        bad = [(f["rule"], f["line"]) for f in result["findings"] if f["severity"] != "참고"]
        self.assertFalse(bad, f"잘못된 경고: {bad}")


if __name__ == "__main__":
    unittest.main()
