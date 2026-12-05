#!/usr/bin/env python3
"""repo-peek 실행 파일. 사용법: python3 peek.py <검사할 폴더>"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from repo_peek.__main__ import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
