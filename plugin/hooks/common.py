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
        # Claude Code는 UTF-8로 보내요. Windows 기본 인코딩(cp949 등)으로 읽으면 한글 경로가 깨져서 바이트로 읽어요.
        raw = sys.stdin.buffer.read() if hasattr(sys.stdin, "buffer") else sys.stdin.read()
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8", errors="replace")
        return json.loads(raw)
    except Exception:
        return {}


def data_dir():
    """보고서와 '이미 본 폴더' 기록을 두는 곳. 플러그인이면 CLAUDE_PLUGIN_DATA, 아니면 ~/.repo-peek."""
    d = os.environ.get("CLAUDE_PLUGIN_DATA") or os.path.join(os.path.expanduser("~"), ".repo-peek")
    # Windows에서 CLAUDE_PLUGIN_DATA가 'C:/Users/...'처럼 / 로 오면 보고서 경로에 / 와 \ 가 섞여 보여서 한 가지로 맞춰요
    d = os.path.abspath(d)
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
        # ensure_ascii=True: 한글을 \uXXXX로 적어서, 어떤 인코딩의 터미널(Windows 포함)에서도 깨지지 않아요
        sys.stdout.write(json.dumps(out, ensure_ascii=True))
