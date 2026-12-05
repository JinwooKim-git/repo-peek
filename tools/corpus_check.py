"""실제 공개 저장소 여러 개를 한꺼번에 검사해서 규칙별 개수를 표로 보여 주는 도구 (오탐 줄이기용).

사용법: python3 tools/corpus_check.py 폴더1 폴더2 ...
"""
import collections
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugin"))
from repo_peek import report, scanner  # noqa: E402

for folder in sys.argv[1:]:
    t = time.time()
    r = scanner.scan(folder)
    c = report.counts(r["findings"])
    took = time.time() - t
    by_rule = collections.Counter((f["severity"], f["rule"]) for f in r["findings"] if f["severity"] != "참고")
    print(f"{folder}  파일 {r['files']}개, {took:.1f}초  → 위험 {c['위험']} · 주의 {c['주의']} · 참고 {c['참고']}")
    for (sev, rule), n in sorted(by_rule.items()):
        print(f"    {sev} {rule}: {n}")
