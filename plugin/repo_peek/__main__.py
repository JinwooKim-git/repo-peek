"""명령어로 실행하는 입구.

사용법:
    python3 peek.py <검사할 폴더> [--out 보고서.md] [--json] [--no-info] [--quick] [--lang en]

끝날 때 돌려주는 번호(exit code): 위험이 있으면 2, 주의만 있으면 1, 없으면 0. 폴더가 없으면 3.
"""
import argparse
import json
import os
import sys

from . import __version__, report, rules, scanner


def main(argv=None):
    p = argparse.ArgumentParser(prog="repo-peek",
                                description="Claude Code로 열기 전에 저장소의 위험 신호를 한국어로 알려 줘요. (파일을 읽기만 해요)")
    p.add_argument("folder", help="검사할 폴더")
    p.add_argument("--out", help="보고서를 이 파일로도 저장해요 (예: 보고서.md)")
    p.add_argument("--json", action="store_true", help="결과를 JSON으로 출력해요 (다른 프로그램용)")
    p.add_argument("--no-info", action="store_true", help="'참고' 항목은 빼고 보여 줘요")
    p.add_argument("--quick", action="store_true", help="설정·스킬·훅 관련 파일만 빠르게 봐요")
    p.add_argument("--lang", choices=["ko", "en"], default=os.environ.get("REPO_PEEK_LANG", "ko"),
                   help="보고서 언어 (기본 ko). English report: --lang en")
    p.add_argument("--version", action="version", version=f"repo-peek {__version__}")
    args = p.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if not os.path.isdir(args.folder):
        msg = "Folder not found" if args.lang == "en" else "폴더를 찾을 수 없어요"
        print(f"{msg}: {args.folder}", file=sys.stderr)
        return 3

    result = scanner.scan(args.folder, quick=args.quick)
    if args.json:
        text = json.dumps(report.to_json_ready(result, args.lang), ensure_ascii=False, indent=2)
    else:
        text = report.render(result, show_info=not args.no_info, lang=args.lang)
    print(text)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")

    c = report.counts(result["findings"])
    return 2 if c[rules.DANGER] else 1 if c[rules.CAUTION] else 0


if __name__ == "__main__":
    sys.exit(main())
