import os
import sys

# 검사 엔진은 plugin/ 폴더 안에 있어요
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugin"))
