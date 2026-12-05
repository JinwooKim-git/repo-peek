"""검사 결과를 쉬운 한국어 보고서로 만드는 부분."""
from . import rules

DISCLAIMER = (
    "이 보고서는 파일을 '읽기만' 해서 찾은 신호예요. 아무것도 안 나와도 안전하다는 뜻은 아니에요.\n"
    "교묘하게 숨긴 악성 코드는 놓칠 수 있으니, 처음 보는 저장소는 꼭 직접 한 번 훑어보세요."
)


# 1번 '자동 실행 목록'에만 보여 주는 항목
INVENTORY_ONLY = {"autorun-hook", "autorun-command-setting", "mcp-server"}


def counts(findings):
    c = {rules.DANGER: 0, rules.CAUTION: 0, rules.INFO: 0}
    for f in findings:
        c[f["severity"]] += 1
    return c


def _where(f):
    return f"{f['file']} {f['line']}번째 줄" if f["line"] else f["file"]


def _block(f):
    lines = [f"[{f['severity']}] {_where(f)}"]
    if f.get("snippet"):
        lines.append(f"  내용: {f['snippet']}")
    lines.append(f"  무엇: {f['what']}")
    lines.append(f"  왜: {f['why']}")
    lines.append(f"  확인법: {f['check']}")
    return "\n".join(lines)


def render(result, show_info=True):
    fs = result["findings"]
    c = counts(fs)
    out = []
    out.append("repo-peek 검사 보고서")
    out.append(f"검사한 폴더: {result['root']}  (파일 {result['files']}개)")
    out.append(f"결과: 위험 {c[rules.DANGER]}개 · 주의 {c[rules.CAUTION]}개 · 참고 {c[rules.INFO]}개")
    out.append("")
    out.append(DISCLAIMER)
    out.append("")

    autorun = [f for f in fs if f["autorun"]]
    out.append("━━ 1. 이 폴더를 Claude Code로 열면 자동으로 실행될 수 있는 것 ━━")
    if autorun:
        for f in autorun:
            out.append(f"- {_where(f)}: {f['what']}")
    else:
        out.append("- 찾지 못했어요. (훅, MCP 서버, 자동 실행 설정 없음)")
    skills = [f for f in fs if f["rule"] == "skill"]
    if skills:
        out.append("  Claude가 상황에 따라 꺼내 쓰는 스킬:")
        out.extend(f"  - {f['file']}: {f['what']}" for f in skills)
    out.append("")

    out.append("━━ 2. 위험과 주의 ━━")
    # 1번에 이미 나온 '자동 실행 목록' 항목은 여기서 반복하지 않아요
    serious = [f for f in fs if f["severity"] != rules.INFO and f["rule"] not in INVENTORY_ONLY]
    if serious:
        out.extend(_block(f) + "\n" for f in serious)
    else:
        out.append("찾지 못했어요.\n")

    if show_info:
        info = [f for f in fs if f["severity"] == rules.INFO and f["rule"] not in INVENTORY_ONLY and f["rule"] != "skill"]
        if info:
            out.append("━━ 3. 참고 ━━")
            out.extend(f"- {_where(f)}: {f['what']}" for f in info)
            out.append("")

    if c[rules.DANGER]:
        out.append("한 줄 판단: 위험 항목을 직접 확인하기 전에는 이 폴더를 Claude Code로 열지 마세요.")
    elif c[rules.CAUTION]:
        out.append("한 줄 판단: 주의 항목을 읽어 보고, 이해가 되면 여세요.")
    else:
        out.append("한 줄 판단: 큰 신호는 없어요. 그래도 처음 보는 저장소라면 README와 스킬을 한 번 읽어 보세요.")
    return "\n".join(out)
