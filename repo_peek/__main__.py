"""명령어로 실행하는 입구.

사용법:
    python -m repo_peek <검사할 폴더> [--out 보고서.md] [--json] [--no-info]

끝날 때 돌려주는 번호(exit code): 위험이 있으면 2, 주의만 있으면 1, 없으면 0.
나중에 Claude Code 훅이 이 번호를 보고 경고를 띄울 수 있어요.
"""
import argparse
import json
import os
import sys

from . import report, rules, scanner


def main(argv=None):
    p = argparse.ArgumentParser(prog="repo-peek", description="Claude Code로 열기 전에 저장소의 위험 신호를 한국어로 알려 줘요.")
    p.add_argument("folder", help="검사할 폴더")
    p.add_argument("--out", help="보고서를 이 파일로도 저장해요 (예: 보고서.md)")
    p.add_argument("--json", action="store_true", help="결과를 JSON으로 출력해요 (다른 프로그램용)")
    p.add_argument("--no-info", action="store_true", help="'참고' 항목은 빼고 보여 줘요")
    args = p.parse_args(argv)

    if not os.path.isdir(args.folder):
        print(f"폴더를 찾을 수 없어요: {args.folder}", file=sys.stderr)
        return 3

    result = scanner.scan(args.folder)
    if args.json:
        text = json.dumps(result, ensure_ascii=False, indent=2)
    else:
        text = report.render(result, show_info=not args.no_info)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(text)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")

    c = report.counts(result["findings"])
    return 2 if c[rules.DANGER] else 1 if c[rules.CAUTION] else 0


if __name__ == "__main__":
    sys.exit(main())
