"""Command-line entry point.

Usage:
    python3 peek.py <folder> [--out report.md] [--json] [--no-info] [--quick] [--lang en|ko]

Exit code: 2 if there is a danger item, 1 if only cautions, 0 otherwise, 3 if the folder is missing.
"""
import argparse
import json
import os
import sys

from . import __version__, lang, report, rules, scanner


def main(argv=None):
    p = argparse.ArgumentParser(prog="repo-peek",
                                description="Shows the risky signals in a repository before you open it in Claude Code, "
                                            "in plain words. Read-only: it never runs what it checks.")
    p.add_argument("folder", help="folder to check")
    p.add_argument("--out", help="also save the report to this file (for example report.md)")
    p.add_argument("--json", action="store_true", help="print the result as JSON (for other programs)")
    p.add_argument("--no-info", action="store_true", help="hide 'note' items")
    p.add_argument("--quick", action="store_true", help="look only at settings, skill, and hook files")
    p.add_argument("--lang", choices=list(lang.SUPPORTED), default=None,
                   help="report language: en or ko (default: REPO_PEEK_LANG, else your computer's language, "
                        "else English). 한국어 보고서: --lang ko")
    p.add_argument("--version", action="version", version=f"repo-peek {__version__}")
    args = p.parse_args(argv)
    args.lang = args.lang or lang.detect()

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
