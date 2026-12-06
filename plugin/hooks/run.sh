#!/bin/sh
# repo-peek 훅 실행기: 쓸 수 있는 파이썬(3.8 이상)을 python3 → python → py 순서로 찾아 검사 스크립트를 실행해요.
# 이유: Windows에는 python3라는 이름이 없거나, 실행하면 스토어만 여는 가짜 python3가 있을 수 있어요.
# 파이썬을 못 찾아도 Claude Code 작업은 막지 않고 조용히 넘어가요.
# 실행할 스크립트는 hooks.json에서 ${CLAUDE_PLUGIN_ROOT}/hooks/... 전체 경로로 받아요. 이름만 오면 이 폴더에서 찾아요.
case "$0" in */*) here=${0%/*} ;; *) here=. ;; esac
case "$1" in */*) script=$1 ;; *) script=$here/$1 ;; esac
for p in python3 python py; do
  if "$p" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)' </dev/null >/dev/null 2>&1; then
    exec "$p" "$script"
  fi
done
echo "repo-peek: 파이썬 3.8 이상을 찾지 못해 검사를 건너뛰었어요." >&2
exit 0
