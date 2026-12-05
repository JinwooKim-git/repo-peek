"""검사 결과를 쉬운 한국어 보고서로 만드는 부분."""
from . import rules

DISCLAIMER = (
    "이 보고서는 파일을 '읽기만' 해서 찾은 신호예요. 아무것도 안 나와도 안전하다는 뜻은 아니에요.\n"
    "교묘하게 숨긴 악성 코드는 놓칠 수 있으니, 처음 보는 저장소는 꼭 직접 한 번 훑어보세요."
)

# 1번 '자동 실행 목록'에만 보여 주는 항목 (2번에서 반복하지 않아요)
INVENTORY_ONLY = {"autorun-hook", "autorun-command-setting", "mcp-server", "monitor", "lsp-server"}

SAFE_OPEN_TIPS = [
    "상위 폴더를 이미 '신뢰'했다면, 그 안에 새로 받은 폴더는 묻지 않고 위 설정이 쓰일 수 있어요.",
    "claude -p(자동 실행 모드)나 SDK로 이 폴더에서 돌리면 신뢰 확인 없이 훅·env가 쓰이고 .mcp.json 서버도 묻지 않고 연결돼요.",
    "꼭 돌려야 한다면: claude -p ... --setting-sources user  (이 폴더의 설정과 .mcp.json을 읽지 않아요)",
    "훅만 끄려면: claude --settings '{\"disableAllHooks\": true}'",
]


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
    if f.get("note"):
        lowered = " → 그래서 판정을 낮췄어요" if f.get("lowered") else ""
        lines.append(f"  참고: {f['note']}{lowered}")
    return "\n".join(lines)


def render(result, show_info=True, title="repo-peek 검사 보고서"):
    fs = result["findings"]
    c = counts(fs)
    out = [title, f"검사한 폴더: {result['root']}  (파일 {result['files']}개{', 빠른 검사' if result.get('quick') else ''})",
           f"결과: 위험 {c[rules.DANGER]}개 · 주의 {c[rules.CAUTION]}개 · 참고 {c[rules.INFO]}개", "", DISCLAIMER, ""]

    autorun = [f for f in fs if f["autorun"]]
    out.append("━━ 1. 자동으로 실행되거나 쓰일 수 있는 것 ━━")
    if not autorun:
        out.append("- 찾지 못했어요. (훅, MCP 서버, 자동 실행 설정, 스킬 훅 없음)")
    for when in rules.WHEN_ORDER:
        group = [f for f in autorun if f.get("when") == when]
        if group:
            out.append(f"[{rules.WHEN_TEXT[when]}]")
            out.extend(f"  - ({f['severity']}) {_where(f)}: {f['what']}" for f in group)
    skills = [f for f in fs if f["rule"] == "skill"]
    if skills:
        out.append(f"[Claude가 상황에 따라 꺼내 쓰는 스킬 {len(skills)}개]")
        out.extend(f"  - {f['file']}: {f['what']}" for f in skills[:20])
        if len(skills) > 20:
            out.append(f"  - … 외 {len(skills) - 20}개")
    if any(f.get("when") in ("open", "open-mcp") for f in autorun):
        out.append("")
        out.append("알아 두면 좋은 점 (Claude Code 공식 문서 기준):")
        out.extend(f"  · {t}" for t in SAFE_OPEN_TIPS)
    out.append("")

    listed = [f for f in fs if f["severity"] != rules.INFO and f["rule"] in INVENTORY_ONLY]
    out.append("━━ 2. 위험과 주의 (1번 목록에 이미 나온 것은 빼고) ━━" if listed else "━━ 2. 위험과 주의 ━━")
    serious = [f for f in fs if f["severity"] != rules.INFO and f["rule"] not in INVENTORY_ONLY]
    if serious:
        out.extend(_block(f) + "\n" for f in serious)
    elif listed:
        out.append(f"1번 목록의 주의·위험 {len(listed)}개 말고는 찾지 못했어요.\n")
    else:
        out.append("찾지 못했어요.\n")

    if show_info:
        info = [f for f in fs if f["severity"] == rules.INFO and f["rule"] not in INVENTORY_ONLY and f["rule"] != "skill"]
        if info:
            out.append("━━ 3. 참고 ━━")
            for f in info[:40]:
                extra = f" ({f['note']})" if f.get("note") else ""
                out.append(f"- {_where(f)}: {f['what']}{extra}")
            if len(info) > 40:
                out.append(f"- … 외 {len(info) - 40}개 (--json으로 전체를 볼 수 있어요)")
            out.append("")

    out.append(verdict(c))
    return "\n".join(out)


def verdict(c):
    if c[rules.DANGER]:
        return "한 줄 판단: 위험 항목을 직접 확인하기 전에는 이 폴더를 Claude Code로 열거나 안의 스크립트를 실행하지 마세요."
    if c[rules.CAUTION]:
        return "한 줄 판단: 주의 항목을 읽어 보고, 이해가 되면 여세요."
    return "한 줄 판단: 큰 신호는 없어요. 그래도 처음 보는 저장소라면 README와 스킬을 한 번 읽어 보세요."


def summary_line(result, label=None):
    """훅에서 쓰는 짧은 한 줄 요약."""
    c = counts(result["findings"])
    name = label or result["root"]
    return f"[repo-peek] {name}: 위험 {c[rules.DANGER]} · 주의 {c[rules.CAUTION]} · 참고 {c[rules.INFO]}"


def top_items(result, limit=5):
    """훅 메시지용: 가장 중요한 항목 몇 개를 짧게."""
    when_rank = {"open": 0, "open-mcp": 1, "nested": 2, "plugin": 3, "skill": 4}
    items = [f for f in result["findings"] if f["severity"] != rules.INFO]
    # 위험 먼저, 그다음 '폴더를 열면 바로' 실행되는 것, 그다음 나머지
    items.sort(key=lambda f: (rules.SEVERITY_ORDER[f["severity"]], when_rank.get(f.get("when"), 5)))
    lines = [f"- [{f['severity']}] {_where(f)}: {f['what']}" for f in items[:limit]]
    if len(items) > limit:
        lines.append(f"- … 외 {len(items) - limit}개")
    return lines
