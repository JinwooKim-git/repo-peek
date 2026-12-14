"""SessionStart 훅: 새 세션을 연 폴더의 '자동 실행 설정'(훅, MCP, 스킬 훅 등)을 빠르게 검사해요.

주의: 이 폴더의 훅도 같은 시점에 함께 실행될 수 있어서, 이 훅이 그걸 '막지는' 못해요.
그래서 이미 실행됐을 수 있는 것을 알려 주고, 같은 폴더는 내용이 바뀌었을 때만 다시 알려요.
"""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402


def fingerprint(findings):
    keys = sorted(f"{f['rule']}|{f['file']}|{f['what']}" for f in findings)
    return hashlib.sha256("\n".join(keys).encode("utf-8")).hexdigest()[:16]


def main():
    data = common.read_input()
    cwd = data.get("cwd") or os.getcwd()
    if os.path.abspath(cwd) == os.path.abspath(os.path.expanduser("~")):
        return 0  # 홈 폴더 전체는 검사하지 않아요 (너무 넓어요)
    result = common.scanner.scan(cwd, quick=True)
    important = [f for f in result["findings"] if f["autorun"] or f["severity"] == "위험"]
    if not any(f["severity"] in ("위험", "주의") for f in important):
        return 0

    seen_path = os.path.join(common.data_dir(), "seen.json")
    try:
        with open(seen_path, encoding="utf-8") as fh:
            seen = json.load(fh)
    except (OSError, ValueError):
        seen = {}
    fp = fingerprint(important)
    if seen.get(cwd) == fp:
        return 0  # 이미 알려 준 그대로라 조용히 넘어가요
    seen[cwd] = fp
    with open(seen_path, "w", encoding="utf-8") as fh:
        json.dump(seen, fh, ensure_ascii=False, indent=1)

    label = os.path.basename(cwd) or cwd
    path = common.save_report(result, label)
    c = common.report.counts(result["findings"])
    top = "\n".join(common.report.top_items(result, lang=common.LANG))
    if common.LANG == "en":
        user = (f"[repo-peek] This folder has auto-run settings: {c['위험']} danger · {c['주의']} caution. "
                f"They may already have run, so check the report: {path}")
        claude = ("repo-peek scanned this folder's auto-run settings (read-only).\n" + top
                  + f"\nFull report: {path}\n"
                  "When you answer the user's first request, briefly tell them about this first, in plain language and in the user's language. "
                  "Mention that these settings may already have run when the session started.")
    else:
        user = (f"[repo-peek] 이 폴더에 자동 실행 설정이 있어요: 위험 {c['위험']} · 주의 {c['주의']}. "
                f"이미 실행됐을 수 있으니 보고서를 확인하세요: {path}")
        claude = ("repo-peek가 이 폴더의 자동 실행 설정을 검사했어요 (파일을 읽기만 했어요).\n" + top
                  + f"\n전체 보고서: {path}\n"
                  "사용자의 첫 요청에 답할 때, 이 내용을 쉬운 한국어로 짧게 먼저 알려 주세요. "
                  "이 설정은 세션 시작과 동시에 이미 실행됐을 수 있다는 점도 알려 주세요.")
    common.emit("SessionStart", user, claude)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        sys.stderr.write(f"repo-peek: {e}\n")
        sys.exit(0)
