"""훅 두 개가 같이 쓰는 도우미.

훅은 Claude Code가 보내 주는 JSON을 표준 입력(stdin)으로 받고,
결과를 JSON으로 표준 출력(stdout)에 내보내요. 실패해도 Claude Code 작업을 막지 않도록 항상 조용히 끝나요.
"""
import datetime
import json
import os
import re
import sys

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PLUGIN_ROOT)

from repo_peek import report, rules, scanner  # noqa: E402,F401

# 보고서·알림 언어. 영어로 받고 싶으면 환경 변수 REPO_PEEK_LANG=en
LANG = "en" if os.environ.get("REPO_PEEK_LANG", "").lower().startswith("en") else "ko"


def read_input():
    try:
        return json.load(sys.stdin)
    except Exception:
        return {}


def data_dir():
    """보고서와 '이미 본 폴더' 기록을 두는 곳. 플러그인이면 CLAUDE_PLUGIN_DATA, 아니면 ~/.repo-peek."""
    d = os.environ.get("CLAUDE_PLUGIN_DATA") or os.path.join(os.path.expanduser("~"), ".repo-peek")
    os.makedirs(d, exist_ok=True)
    return d


def save_report(result, label):
    folder = os.path.join(data_dir(), "reports")
    os.makedirs(folder, exist_ok=True)
    safe = re.sub(r"[^\w.-]+", "_", label)[:60] or "folder"
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    path = os.path.join(folder, f"{stamp}-{safe}.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(report.render(result, lang=LANG) + "\n")
    return path


def emit(event, user_message=None, claude_context=None):
    out = {}
    if user_message:
        out["systemMessage"] = user_message
    if claude_context:
        out["hookSpecificOutput"] = {"hookEventName": event, "additionalContext": claude_context}
    if out:
        sys.stdout.write(json.dumps(out, ensure_ascii=False))
