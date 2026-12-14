"""플러그인 훅 시험: Claude Code가 훅에 보내는 JSON을 흉내 내서, 훅이 제대로 반응하는지 확인해요."""
import json
import os
import re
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
    env = dict(os.environ, CLAUDE_PLUGIN_DATA=data_dir, REPO_PEEK_LANG="ko")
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

    def test_clone_with_only_npm_scripts_is_quiet(self):
        # npm install 때 실행되는 스크립트(참고)만 있는 저장소는 clone 알림을 띄우지 않아요
        repo = os.path.join(self.tmp, "npm-only")
        os.makedirs(repo)
        with open(os.path.join(repo, "package.json"), "w") as f:
            f.write('{"scripts": {"prepare": "husky"}}')
        code, out, err = run_hook("after_bash.py", self.bash_payload("git clone https://example.invalid/npm-only"),
                                  self.data)
        self.assertEqual((code, out), (0, ""), err)

    def test_report_path_uses_one_separator(self):
        # Windows에서 CLAUDE_PLUGIN_DATA가 / 로 오면 경로에 / 와 \ 가 섞여 보이던 문제(사용자 PC 시험에서 발견)
        data = self.data.replace(os.sep, "/") + "/extra/.."
        code, out, err = run_hook("after_bash.py", self.bash_payload("git clone https://x.invalid/bad-hooks"), data)
        self.assertEqual(code, 0, err)
        m = re.search(r"\(보고서: (.+?)\)\s*$", json.loads(out)["systemMessage"], re.M)
        self.assertIsNotNone(m)
        path = m.group(1)
        self.assertEqual(path, os.path.normpath(path))
        self.assertTrue(os.path.isfile(path))

    def test_other_commands_are_quiet(self):
        code, out, err = run_hook("after_bash.py", self.bash_payload("ls -la"), self.data)
        self.assertEqual((code, out), (0, ""), err)

    def test_broken_input_never_blocks(self):
        env = dict(os.environ, CLAUDE_PLUGIN_DATA=self.data, REPO_PEEK_LANG="ko")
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


@unittest.skipIf(os.name == "nt" or not shutil.which("sh"), "sh가 있는 환경에서만 시험해요")
class LauncherTest(unittest.TestCase):
    """hooks/run.sh 가 python3가 없거나 가짜(스토어 stub)여도 다른 파이썬을 찾아 실행하는지."""

    def setUp(self):
        self.bin = tempfile.mkdtemp()
        self.data = tempfile.mkdtemp()
        self.payload = json.dumps({"cwd": os.path.join(SAMPLES, "try-me"), "hook_event_name": "SessionStart",
                                   "source": "startup"})

    def tearDown(self):
        shutil.rmtree(self.bin)
        shutil.rmtree(self.data)

    def run_launcher(self, script="on_start.py"):
        env = dict(os.environ, PATH=self.bin, CLAUDE_PLUGIN_DATA=self.data, REPO_PEEK_LANG="ko")
        sh = shutil.which("sh")
        return subprocess.run([sh, os.path.join(PLUGIN, "hooks", "run.sh"), script], input=self.payload,
                              capture_output=True, text=True, env=env, timeout=60)

    def test_full_script_path_like_hooks_json(self):
        # hooks.json은 스크립트를 ${CLAUDE_PLUGIN_ROOT}/hooks/on_start.py 처럼 전체 경로로 넘겨요
        os.symlink(sys.executable, os.path.join(self.bin, "python3"))
        p = self.run_launcher(os.path.join(os.path.abspath(PLUGIN), "hooks", "on_start.py"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("[repo-peek]", json.loads(p.stdout)["systemMessage"])

    def test_fake_python3_then_real_python(self):
        stub = os.path.join(self.bin, "python3")
        with open(stub, "w") as f:
            f.write("#!/bin/sh\nexit 49\n")
        os.chmod(stub, 0o755)
        os.symlink(sys.executable, os.path.join(self.bin, "python"))
        p = self.run_launcher()
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("[repo-peek]", json.loads(p.stdout)["systemMessage"])

    def test_no_python_is_quiet_and_never_blocks(self):
        p = self.run_launcher()
        self.assertEqual((p.returncode, p.stdout), (0, ""))
        self.assertIn("파이썬", p.stderr)


if __name__ == "__main__":
    unittest.main()
