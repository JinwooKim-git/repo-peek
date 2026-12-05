"""검사 결과를 쉬운 한국어(또는 영어) 보고서로 만드는 부분."""
import copy
import re

from . import en, rules

# 1번 '자동 실행 목록'에만 보여 주는 항목 (2번에서 반복하지 않아요)
INVENTORY_ONLY = {"autorun-hook", "autorun-command-setting", "mcp-server", "monitor", "lsp-server"}

KO = {
    "title": "repo-peek 검사 보고서",
    "folder": "검사한 폴더: {root}  (파일 {files}개{quick})",
    "quick": ", 빠른 검사",
    "result": "결과: 위험 {d}개 · 주의 {c}개 · 참고 {i}개",
    "disclaimer": (
        "이 보고서는 파일을 '읽기만' 해서 찾은 신호예요. 아무것도 안 나와도 안전하다는 뜻은 아니에요.\n"
        "교묘하게 숨긴 악성 코드는 놓칠 수 있으니, 처음 보는 저장소는 꼭 직접 한 번 훑어보세요."
    ),
    "sec1": "━━ 1. 자동으로 실행되거나 쓰일 수 있는 것 ━━",
    "sec1_none": "- 찾지 못했어요. (훅, MCP 서버, 자동 실행 설정, 스킬 훅 없음)",
    "skills": "[Claude가 상황에 따라 꺼내 쓰는 스킬 {n}개]",
    "more": "  - … 외 {n}개",
    "tips_title": "알아 두면 좋은 점 (Claude Code 공식 문서 기준):",
    "tips": [
        "상위 폴더를 이미 '신뢰'했다면, 그 안에 새로 받은 폴더는 묻지 않고 위 설정이 쓰일 수 있어요.",
        "claude -p(자동 실행 모드)나 SDK로 이 폴더에서 돌리면 신뢰 확인 없이 훅·env가 쓰이고 .mcp.json 서버도 묻지 않고 연결돼요.",
        "꼭 돌려야 한다면: claude -p ... --setting-sources user  (이 폴더의 설정과 .mcp.json을 읽지 않아요)",
        "훅만 끄려면: claude --settings '{\"disableAllHooks\": true}'",
    ],
    "sec2": "━━ 2. 위험과 주의 ━━",
    "sec2_listed": "━━ 2. 위험과 주의 (1번 목록에 이미 나온 것은 빼고) ━━",
    "sec2_none": "찾지 못했어요.\n",
    "sec2_only_listed": "1번 목록의 주의·위험 {n}개 말고는 찾지 못했어요.\n",
    "sec3": "━━ 3. 참고 ━━",
    "sec3_more": "- … 외 {n}개 (--json으로 전체를 볼 수 있어요)",
    "where_line": "{file} {line}번째 줄",
    "content": "  내용: ",
    "what": "  무엇: ",
    "why": "  왜: ",
    "check": "  확인법: ",
    "note": "  참고: ",
    "lowered": " → 그래서 판정을 낮췄어요",
    "verdict_danger": "한 줄 판단: 위험 항목을 직접 확인하기 전에는 이 폴더를 Claude Code로 열거나 안의 스크립트를 실행하지 마세요.",
    "verdict_caution": "한 줄 판단: 주의 항목을 읽어 보고, 이해가 되면 여세요.",
    "verdict_none": "한 줄 판단: 큰 신호는 없어요. 그래도 처음 보는 저장소라면 README와 스킬을 한 번 읽어 보세요.",
}

# 예전 이름도 그대로 쓸 수 있게 남겨 둬요
DISCLAIMER = KO["disclaimer"]
SAFE_OPEN_TIPS = KO["tips"]

_MORE_SAME = re.compile(r"^이 파일에 같은 종류가 (\d+)개 더 있어요$")


def _texts(lang):
    return en.TEXT if lang == "en" else KO


def _sev(severity, lang):
    return en.SEVERITY.get(severity, severity) if lang == "en" else severity


def _note_en(note):
    parts = []
    for part in note.split(" · "):
        m = _MORE_SAME.match(part)
        if m:
            parts.append(en.TEXT["more_same"].format(n=m.group(1)))
        else:
            parts.append(en.NOTES.get(part, part))
    return " · ".join(parts)


def localize(result, lang):
    """검사 결과의 설명 글을 다른 언어로 바꾼 사본을 돌려줘요. 판정(severity) 값은 그대로 둬요."""
    if lang != "en":
        return result
    out = copy.deepcopy(result)
    for f in out["findings"]:
        t = en.RULES.get(f["rule"])
        if t:
            params = dict(f.get("params") or {})
            if "kind" in params:
                params["kind"] = en.KIND.get(params["kind"], params["kind"])
            if params.get("description") == "(설명 없음)":
                params["description"] = en.TEXT["no_desc"]
            if params.get("value", "").endswith(" 외"):
                params["value"] = params["value"][:-2] + en.TEXT["and_more"]
            try:
                f["what"], f["why"] = t["what"].format(**params), t["why"].format(**params)
            except (KeyError, IndexError):
                pass  # 값이 모자라면 원래 글을 그대로 둬요
            f["check"] = t["check"]
        if f.get("note"):
            f["note"] = _note_en(f["note"])
    out["lang"] = "en"
    return out


def counts(findings):
    c = {rules.DANGER: 0, rules.CAUTION: 0, rules.INFO: 0}
    for f in findings:
        c[f["severity"]] += 1
    return c


def _where(f, lang="ko"):
    return _texts(lang)["where_line"].format(file=f["file"], line=f["line"]) if f["line"] else f["file"]


def _block(f, lang="ko"):
    T = _texts(lang)
    lines = [f"[{_sev(f['severity'], lang)}] {_where(f, lang)}"]
    if f.get("snippet"):
        lines.append(T["content"] + f["snippet"])
    lines.append(T["what"] + f["what"])
    lines.append(T["why"] + f["why"])
    lines.append(T["check"] + f["check"])
    if f.get("note"):
        lowered = T["lowered"] if f.get("lowered") else ""
        lines.append(T["note"] + f["note"] + lowered)
    return "\n".join(lines)


def render(result, show_info=True, title=None, lang="ko"):
    T = _texts(lang)
    result = localize(result, lang)
    fs = result["findings"]
    c = counts(fs)
    out = [title or T["title"],
           T["folder"].format(root=result["root"], files=result["files"], quick=T["quick"] if result.get("quick") else ""),
           T["result"].format(d=c[rules.DANGER], c=c[rules.CAUTION], i=c[rules.INFO]), "", T["disclaimer"], ""]

    autorun = [f for f in fs if f["autorun"]]
    out.append(T["sec1"])
    if not autorun:
        out.append(T["sec1_none"])
    when_text = en.WHEN if lang == "en" else rules.WHEN_TEXT
    for when in rules.WHEN_ORDER:
        group = [f for f in autorun if f.get("when") == when]
        if group:
            out.append(f"[{when_text[when]}]")
            out.extend(f"  - ({_sev(f['severity'], lang)}) {_where(f, lang)}: {f['what']}" for f in group)
    skills = [f for f in fs if f["rule"] == "skill"]
    if skills:
        out.append(T["skills"].format(n=len(skills)))
        out.extend(f"  - {f['file']}: {f['what']}" for f in skills[:20])
        if len(skills) > 20:
            out.append(T["more"].format(n=len(skills) - 20))
    if any(f.get("when") in ("open", "open-mcp") for f in autorun):
        out.append("")
        out.append(T["tips_title"])
        out.extend(f"  · {t}" for t in T["tips"])
    out.append("")

    listed = [f for f in fs if f["severity"] != rules.INFO and f["rule"] in INVENTORY_ONLY]
    out.append(T["sec2_listed"] if listed else T["sec2"])
    serious = [f for f in fs if f["severity"] != rules.INFO and f["rule"] not in INVENTORY_ONLY]
    if serious:
        out.extend(_block(f, lang) + "\n" for f in serious)
    elif listed:
        out.append(T["sec2_only_listed"].format(n=len(listed)))
    else:
        out.append(T["sec2_none"])

    if show_info:
        # 1번 목록에 이미 나온 자동 실행 항목과 스킬 목록은 다시 적지 않아요
        info = [f for f in fs if f["severity"] == rules.INFO and f["rule"] not in INVENTORY_ONLY
                and f["rule"] != "skill" and not f["autorun"]]
        if info:
            out.append(T["sec3"])
            for f in info[:40]:
                extra = f" ({f['note']})" if f.get("note") else ""
                out.append(f"- {_where(f, lang)}: {f['what']}{extra}")
            if len(info) > 40:
                out.append(T["sec3_more"].format(n=len(info) - 40))
            out.append("")

    out.append(verdict(c, lang))
    return "\n".join(out)


def verdict(c, lang="ko"):
    T = _texts(lang)
    if c[rules.DANGER]:
        return T["verdict_danger"]
    if c[rules.CAUTION]:
        return T["verdict_caution"]
    return T["verdict_none"]


def to_json_ready(result, lang="ko"):
    """--json 출력용. 영어일 때는 판정 값도 danger/caution/info로 바꿔요."""
    result = localize(result, lang)
    if lang == "en":
        for f in result["findings"]:
            f["severity"] = en.SEVERITY_JSON.get(f["severity"], f["severity"])
    return result


def summary_line(result, label=None, lang="ko"):
    """훅에서 쓰는 짧은 한 줄 요약."""
    c = counts(result["findings"])
    name = label or result["root"]
    if lang == "en":
        return f"[repo-peek] {name}: {c[rules.DANGER]} danger · {c[rules.CAUTION]} caution · {c[rules.INFO]} info"
    return f"[repo-peek] {name}: 위험 {c[rules.DANGER]} · 주의 {c[rules.CAUTION]} · 참고 {c[rules.INFO]}"


def top_items(result, limit=5, lang="ko"):
    """훅 메시지용: 가장 중요한 항목 몇 개를 짧게."""
    when_rank = {"open": 0, "open-mcp": 1, "nested": 2, "plugin": 3, "skill": 4, "install": 5}
    items = [f for f in localize(result, lang)["findings"] if f["severity"] != rules.INFO]
    # 위험 먼저, 그다음 '폴더를 열면 바로' 실행되는 것, 그다음 나머지
    items.sort(key=lambda f: (rules.SEVERITY_ORDER[f["severity"]], when_rank.get(f.get("when"), 5)))
    lines = [f"- [{_sev(f['severity'], lang)}] {_where(f, lang)}: {f['what']}" for f in items[:limit]]
    if len(items) > limit:
        lines.append(_texts(lang)["more"].strip().replace("  ", "").format(n=len(items) - limit))
    return lines
