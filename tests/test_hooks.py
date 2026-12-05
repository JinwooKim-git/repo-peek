"""플러그인 훅 시험: Claude Code가 훅에 보내는 JSON을 흉내 내서, 훅이 제대로 반응하는지 확인해요."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "plugin")
SAMPLES = os.path.join(HERE, "..", "samples")
sys.path.insert(0, os.path.join(PLUGIN, "hooks"))

import after_bash  # noqa: E402


class CloneParseTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        for name in ("tool", "my-dir", "evil", "skills", "sub/evil2"):
            os.makedirs(os.path.join(self.tmp, name))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def targets(self, cmd):
        return [os.path.relpath(p, self.tmp) for p in after_bash.clone_targets(cmd, self.tmp)]

    def test_cases(self):
        cases = [
            ("git clone https://github.com/a/tool", ["tool"]),
            ("git clone https://github.com/a/tool.git", ["tool"]),
            ("git clone --depth 1 https://github.com/a/tool my-dir", ["my-dir"]),
            ("git clone -b main git@github.com:a/evil.git", ["evil"]),
            ("cd sub && git clone https://x.invalid/evil2", [os.path.join("sub", "evil2")]),
            ("git -C sub clone https://x.invalid/evil2.git", [os.path.join("sub", "evil2")]),
            ("gh repo clone a/skills", ["skills"]),
            ("gh repo clone a/x my-dir -- --depth 1", ["my-dir"]),
            ("git clone https://x.invalid/tool && git clone https://x.invalid/evil", ["tool", "evil"]),
            ("echo git clone is great", []),
            ("git status", []),
            ("git clone https://x.invalid/does-not-exist", []),
        ]
        for cmd, expected in cases:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.targets(cmd), expected)


def run_hook(script, payload, data_dir):
    env = dict(os.environ, CLAUDE_PLUGIN_DATA=data_dir)
    p = subprocess.run([sys.executable, os.path.join(PLUGIN, "hooks", script)], input=json.dumps(payload),
                       capture_output=True, text=True, env=env, timeout=60)
    return p.returncode, p.stdout, p.stderr


class HookRunTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.data = tempfile.mkdtemp()
        shutil.copytree(os.path.join(SAMPLES, "bad-hooks"), os.path.join(self.tmp, "bad-hooks"))
        shutil.copytree(os.path.join(SAMPLES, "safe-repo"), os.path.join(self.tmp, "safe-repo"))

    def tearDown(self):
        shutil.rmtree(self.tmp)
        shutil.rmtree(self.data)

    def bash_payload(self, command):
        return {"session_id": "t", "cwd": self.tmp, "hook_event_name": "PostToolUse", "tool_name": "Bash",
                "tool_input": {"command": command}, "tool_response": {"stdout": "", "stderr": ""}}

    def test_after_clone_of_bad_repo_warns(self):
        code, out, err = run_hook("after_bash.py", self.bash_payload("git clone https://x.invalid/bad-hooks"), self.data)
        self.assertEqual(code, 0, err)
        msg = json.loads(out)
        self.assertIn("위험", msg["systemMessage"])
        self.assertEqual(msg["hookSpecificOutput"]["hookEventName"], "PostToolUse")
        self.assertIn("사용자에게", msg["hookSpecificOutput"]["additionalContext"])
        self.assertTrue(os.listdir(os.path.join(self.data, "reports")))

    def test_after_clone_of_safe_repo_is_quiet(self):
        code, out, err = run_hook("after_bash.py", self.bash_payload("git clone https://x.invalid/safe-repo"), self.data)
        self.assertEqual((code, out), (0, ""), err)

    def test_other_commands_are_quiet(self):
        code, out, err = run_hook("after_bash.py", self.bash_payload("ls -la"), self.data)
        self.assertEqual((code, out), (0, ""), err)

    def test_broken_input_never_blocks(self):
        env = dict(os.environ, CLAUDE_PLUGIN_DATA=self.data)
        p = subprocess.run([sys.executable, os.path.join(PLUGIN, "hooks", "after_bash.py")], input="not json",
                           capture_output=True, text=True, env=env)
        self.assertEqual(p.returncode, 0)

    def test_session_start_warns_once(self):
        payload = {"session_id": "t", "cwd": os.path.join(self.tmp, "bad-hooks"), "hook_event_name": "SessionStart",
                   "source": "startup"}
        code, out, err = run_hook("on_start.py", payload, self.data)
        self.assertEqual(code, 0, err)
        self.assertIn("자동 실행", json.loads(out)["systemMessage"])
        code, out2, err = run_hook("on_start.py", payload, self.data)
        self.assertEqual(out2, "", "같은 폴더는 바뀌지 않았으면 다시 알리지 않아요")

    def test_session_start_safe_is_quiet(self):
        payload = {"cwd": os.path.join(self.tmp, "safe-repo"), "hook_event_name": "SessionStart", "source": "startup"}
        code, out, err = run_hook("on_start.py", payload, self.data)
        self.assertEqual((code, out), (0, ""), err)


if __name__ == "__main__":
    unittest.main()
