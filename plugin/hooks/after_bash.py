"""PostToolUse(Bash) 훅: Claude가 방금 'git clone'이나 'gh repo clone'을 했다면 받은 폴더를 바로 검사해요.

- 검사는 파일을 읽기만 해요. 받은 폴더의 어떤 것도 실행하지 않아요.
- 위험·주의가 있으면 사용자에게 짧은 경고를, Claude에게는 '먼저 사용자에게 알리라'는 안내를 보내요.
- 아무것도 없으면 조용히 끝나요.
"""
import os
import shlex
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

# git clone 옵션 중 '값을 하나 더 받는' 것들 (그 값은 저장소 주소나 폴더가 아니에요)
GIT_OPTS_WITH_VALUE = {"-b", "--branch", "-o", "--origin", "--depth", "-c", "--config", "--reference",
                       "--reference-if-able", "--filter", "-j", "--jobs", "--separate-git-dir", "--template",
                       "-u", "--upload-pack", "--shallow-since", "--shallow-exclude", "--server-option",
                       "--bundle-uri", "--revision"}
SEPARATORS = {"&&", "||", ";", "|", "&"}


def _default_dir(repo):
    repo = repo.rstrip("/")
    name = repo.split("/")[-1].split(":")[-1]
    if name.endswith(".git"):
        name = name[:-4]
    return name


def clone_targets(command, cwd):
    """명령에서 clone된 폴더 경로들을 찾아요. (cd로 옮겨 간 위치도 따라가요)"""
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|")
        lexer.whitespace_split = True
        tokens = list(lexer)
    except ValueError:
        return []
    segments, cur = [], []
    for t in tokens:
        if t in SEPARATORS or set(t) <= set(";&|"):
            if cur:
                segments.append(cur)
            cur = []
        else:
            cur.append(t)
    if cur:
        segments.append(cur)

    targets = []
    here = cwd
    for seg in segments:
        if seg[0] == "cd" and len(seg) >= 2:
            here = os.path.normpath(os.path.join(here, os.path.expanduser(seg[1])))
            continue
        base = here
        repo = folder = None
        if seg[0] == "git":
            i = 1
            while i < len(seg) and seg[i] != "clone":
                if seg[i] == "-C" and i + 1 < len(seg):
                    base = os.path.normpath(os.path.join(base, os.path.expanduser(seg[i + 1])))
                    i += 2
                    continue
                if seg[i] in ("-c",) and i + 1 < len(seg):
                    i += 2
                    continue
                i += 1
            if i >= len(seg):
                continue
            positional = []
            j = i + 1
            while j < len(seg):
                a = seg[j]
                if a == "--":
                    positional.extend(seg[j + 1:])
                    break
                if a in GIT_OPTS_WITH_VALUE:
                    j += 2
                    continue
                if a.startswith("-"):
                    j += 1
                    continue
                positional.append(a)
                j += 1
            if not positional:
                continue
            repo = positional[0]
            folder = positional[1] if len(positional) > 1 else _default_dir(repo)
        elif seg[:3] == ["gh", "repo", "clone"] and len(seg) >= 4:
            positional = [a for a in seg[3:] if not a.startswith("-")]
            if "--" in seg:
                positional = [a for a in seg[3:seg.index("--")] if not a.startswith("-")]
            repo = positional[0]
            folder = positional[1] if len(positional) > 1 else _default_dir(repo)
        if folder:
            path = os.path.normpath(os.path.join(base, os.path.expanduser(folder)))
            if os.path.isdir(path) and path not in targets:
                targets.append(path)
    return targets


def main():
    data = common.read_input()
    if data.get("tool_name") not in (None, "Bash"):
        return 0
    command = (data.get("tool_input") or {}).get("command", "")
    if "clone" not in command:
        return 0
    cwd = data.get("cwd") or os.getcwd()
    user_lines, claude_lines = [], []
    for target in clone_targets(command, cwd):
        result = common.scanner.scan(target)
        c = common.report.counts(result["findings"])
        # npm install 때만 실행되는 스크립트(참고)만 있으면 조용히 넘어가요 (너무 흔해서)
        autorun = [f for f in result["findings"] if f["autorun"] and f.get("when") != "install"]
        if not (c["위험"] or c["주의"] or autorun):
            continue
        label = os.path.basename(target)
        path = common.save_report(result, label)
        lang = common.LANG
        top = "\n".join(common.report.top_items(result, lang=lang))
        if lang == "en":
            user_lines.append(common.report.summary_line(result, label, lang) + f"  (report: {path})")
            claude_lines.append(
                f"repo-peek just scanned the cloned folder {target}. "
                f"{c['위험']} danger, {c['주의']} caution, {len(autorun)} auto-run items.\n{top}\n"
                f"Full report: {path}\n"
                "Before moving on, tell the user about this result first, in plain language and in the user's language. "
                "Until the user has checked it, do not run that folder's install scripts or suggest opening it in Claude Code."
            )
            continue
        user_lines.append(common.report.summary_line(result, label) + f"  (보고서: {path})")
        claude_lines.append(
            f"repo-peek가 방금 받은 폴더 {target} 를 검사했어요. "
            f"위험 {c['위험']}개, 주의 {c['주의']}개, 자동 실행 항목 {len(autorun)}개.\n"
            + top
            + f"\n전체 보고서: {path}\n"
            "다음 작업으로 넘어가기 전에 이 결과를 사용자에게 쉬운 한국어로 먼저 알려 주세요. "
            "사용자가 확인하기 전에는 그 폴더의 설치 스크립트를 실행하거나, 그 폴더에서 Claude Code를 열자고 권하지 마세요."
        )
    if user_lines:
        common.emit("PostToolUse", "\n".join(user_lines), "\n\n".join(claude_lines))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # 검사기가 고장 나도 Claude Code 작업은 막지 않아요
        sys.stderr.write(f"repo-peek: {e}\n")
        sys.exit(0)
