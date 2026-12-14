"""PDF 파일 읽기.

PDF로 배포되는 AI 지시문(세팅 프롬프트 등)도 검사하려고, 쪽마다 글자를 꺼내요.
- 글자 꺼내기는 pypdf가 설치돼 있을 때만 해요(선택). 없으면 '읽지 못했다'고 알려요.
- PDF 안의 자바스크립트·프로그램 실행·첨부 파일 표시는 표준 라이브러리만으로 찾아요.
이 파일도 PDF를 '읽기만' 해요. PDF 안의 어떤 것도 실행하지 않아요.
"""
import re
import zlib

MAX_PDF_BYTES = 30_000_000
MAX_PAGES = 300
MAX_STREAM_BYTES = 5_000_000  # 압축을 푼 뒤 이 크기까지만 봐요 (압축 폭탄 막기)

# 열 때 움직일 수 있는 부분을 가리키는 PDF 이름표
ACTIVE_NAMES = [
    # 동작(Action)의 종류로 쓰였거나, 값(글·참조·사전)이 바로 뒤따를 때만 봐요. 그림 데이터 속 우연한 글자는 빼요.
    (re.compile(rb"/S\s*/JavaScript\b|/JS\s*(\(|<|\d+\s+\d+\s+R)|/JavaScript\s*(<<|\d+\s+\d+\s+R)"), "JavaScript"),
    (re.compile(rb"/S\s*/Launch\b"), "Launch"),
    (re.compile(rb"/EmbeddedFiles\s*(<<|\d+\s+\d+\s+R)|/Type\s*/EmbeddedFile\b"), "EmbeddedFile"),
]
_STREAM = re.compile(rb"stream\r?\n(.*?)\r?\n?endstream", re.S)


def _inflate(data):
    try:
        d = zlib.decompressobj()
        return d.decompress(data, MAX_STREAM_BYTES)
    except zlib.error:
        return b""


def active_parts(data):
    """PDF 안에서 찾은 '움직이는 부분' 이름 목록 (압축된 부분도 풀어서 봐요)."""
    found = set()
    chunks = [data]
    total = 0
    for m in _STREAM.finditer(data):
        if total > MAX_STREAM_BYTES * 4:
            break
        raw = _inflate(m.group(1))
        total += len(raw)
        if raw:
            chunks.append(raw)
    for chunk in chunks:
        for pattern, name in ACTIVE_NAMES:
            if pattern.search(chunk):
                found.add(name)
    return sorted(found)


def have_reader():
    try:
        import pypdf  # noqa: F401
        return True
    except Exception:
        return False


def page_texts(path):
    """쪽별 글자 목록을 돌려줘요. pypdf가 없으면 None, 읽다가 실패하면 예외 메시지(str)."""
    try:
        import logging
        import pypdf
    except Exception:
        return None
    logging.getLogger("pypdf").setLevel(logging.ERROR)  # 깨진 PDF 경고로 보고서를 어지럽히지 않게
    try:
        reader = pypdf.PdfReader(path)
        if reader.is_encrypted:
            try:
                reader.decrypt("")
            except Exception:
                return "encrypted"
        out = []
        for i, page in enumerate(reader.pages):
            if i >= MAX_PAGES:
                break
            try:
                out.append(page.extract_text() or "")
            except Exception:
                out.append("")
        return out
    except Exception as e:  # 깨진 PDF
        return type(e).__name__
