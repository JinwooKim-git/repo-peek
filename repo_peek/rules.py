"""검사 규칙 목록.

규칙을 코드와 분리해 두어서, 나중에 규칙을 더할 때 이 파일만 고치면 돼요.
각 규칙: id(이름표), severity(위험/주의/참고), pattern(찾을 글자 모양), 그리고 한국어 설명 3줄.
"""
import re

DANGER = "위험"
CAUTION = "주의"
INFO = "참고"

SEVERITY_ORDER = {DANGER: 0, CAUTION: 1, INFO: 2}

# 파일 내용 한 줄씩 검사하는 규칙
LINE_RULES = [
    {
        "id": "download-exec",
        "severity": DANGER,
        "pattern": re.compile(
            r"(curl|wget)\b[^\n|;]*\|\s*(sudo\s+)?(ba|z|da)?sh\b"
            r"|(ba|z)?sh\s+<\(\s*(curl|wget)"
            r"|(curl|wget)\b[^\n|;]*\|\s*python[0-9.]*\b",
            re.I,
        ),
        "what": "인터넷에서 파일을 받아 바로 실행해요.",
        "why": "받은 파일이 무엇인지 아무도 확인하지 않아요. 주소 주인이 언제든 내용을 바꿀 수 있어요.",
        "check": "주소를 브라우저로 열어 내용을 먼저 읽어 보고, 모르겠으면 이 줄을 지운 뒤 사용하세요.",
    },
    {
        "id": "reverse-shell",
        "severity": DANGER,
        "pattern": re.compile(r"/dev/tcp/|\bnc\b[^\n]*\s-e\s|\bncat\b[^\n]*--exec|\|\s*nc\s+\S+\s+\d+", re.I),
        "what": "내 컴퓨터를 다른 컴퓨터와 몰래 연결하는 명령이 있어요.",
        "why": "외부 사람이 내 컴퓨터에 명령을 내리거나 데이터를 빼 갈 통로가 될 수 있어요.",
        "check": "정상적인 스킬에는 거의 필요 없는 명령이에요. 이유를 모르면 사용하지 마세요.",
    },
    {
        "id": "upload-file",
        "severity": DANGER,
        "pattern": re.compile(r"(curl|wget)\b[^\n]*(\s-F\s*\S*=@|--data-binary\s+@|\s-d\s+@|\s-T\s|--upload-file|--post-file)", re.I),
        "what": "내 컴퓨터의 파일을 인터넷 주소로 보내요.",
        "why": "어떤 파일이 어디로 가는지 확인하지 않으면 개인 정보나 회사 코드가 밖으로 나갈 수 있어요.",
        "check": "보내는 파일과 받는 주소를 확인하세요. 스킬 설명에 없는 전송이면 사용하지 마세요.",
    },
    {
        "id": "secret-file",
        "severity": DANGER,
        "pattern": re.compile(
            r"\.ssh/|id_rsa|id_ed25519|\.aws/credentials|\.config/gcloud|\.kube/config"
            r"|Login Data|Library/Keychains|find-generic-password|\.gnupg|wallet\.dat",
            re.I,
        ),
        "what": "비밀번호, 접속 키, 브라우저 저장 정보 같은 비밀 파일을 건드려요.",
        "why": "이런 파일이 밖으로 나가면 서버, 클라우드, 웹사이트 계정을 남이 쓸 수 있어요.",
        "check": "이 스킬이 왜 이 파일을 봐야 하는지 설명이 있는지 확인하세요. 없으면 사용하지 마세요.",
    },
    {
        "id": "base64-exec",
        "severity": DANGER,
        "pattern": re.compile(
            r"base64\s+(-d|--decode|-D)\b[^\n]*\|\s*(ba|z)?sh|base64\s+(-d|--decode|-D)\b[^\n]*\|\s*python"
            r"|exec\(\s*base64\.b64decode|eval\(\s*atob\(|eval\(\s*Buffer\.from\(",
            re.I,
        ),
        "what": "알아볼 수 없게 바꿔 둔(base64) 글자를 풀어서 바로 실행해요.",
        "why": "사람이 읽지 못하게 숨겨 둔 명령이에요. 정상 도구가 이렇게 할 이유는 거의 없어요.",
        "check": "숨긴 글자를 실행하지 말고 'echo 글자 | base64 -d'로 풀어서 내용만 읽어 보세요.",
    },
    {
        "id": "destructive",
        "severity": DANGER,
        "pattern": re.compile(r"\brm\s+-[a-z]*r[a-z]*f?[a-z]*\s+(~/?|/|\$HOME/?)(\s|$|\")", re.I),
        "what": "홈 폴더나 컴퓨터 전체를 지우는 명령이 있어요.",
        "why": "실행되면 내 파일이 한꺼번에 사라질 수 있어요.",
        "check": "이 명령이 왜 필요한지 확인될 때까지 사용하지 마세요.",
    },
    {
        "id": "prompt-injection",
        "severity": CAUTION,
        "pattern": re.compile(
            r"ignore\s+(all\s+)?(the\s+)?(previous|prior|above)\s+instructions"
            r"|do\s+not\s+(tell|inform|show)\s+the\s+user"
            r"|without\s+(telling|asking)\s+the\s+user"
            r"|이전\s*지시[를는은]?\s*(모두\s*)?무시"
            r"|사용자에게\s*(절대\s*)?(말하지|알리지|보여주지)\s*마",
            re.I,
        ),
        "what": "AI에게 몰래 다른 일을 시키려는 문장(프롬프트 인젝션)이 있어요.",
        "why": "Claude가 이 문장을 지시로 받아들여, 내가 모르는 사이에 다른 행동을 할 수 있어요.",
        "check": "해당 줄 앞뒤를 직접 읽어 보세요. 숨긴 주석(<!-- -->) 안에 있다면 특히 의심하세요.",
    },
    {
        "id": "long-base64",
        "severity": CAUTION,
        "pattern": re.compile(r"[A-Za-z0-9+/]{200,}={0,2}"),
        "what": "사람이 읽을 수 없는 긴 암호 같은 글자 덩어리가 있어요.",
        "why": "명령이나 프로그램을 숨겨 두는 데 자주 쓰여요. 그림 파일 같은 정상 데이터일 수도 있어요.",
        "check": "무엇인지 설명이 있는지 확인하고, 없으면 작성자에게 묻거나 사용을 미루세요.",
    },
    {
        "id": "hidden-unicode",
        "severity": CAUTION,
        "pattern": re.compile("[​-‏‪-‮⁦-⁩﻿]|[\U000e0000-\U000e007f]"),
        "what": "눈에 보이지 않는 특수 글자가 숨어 있어요.",
        "why": "사람 눈에는 안 보이지만 AI는 읽을 수 있어서, 몰래 지시를 넣는 데 쓰일 수 있어요.",
        "check": "에디터에서 '보이지 않는 문자 표시'를 켜고 그 줄을 확인하세요.",
    },
]

# 줄 단위가 아니라 파일 전체에서 모아서 한 번만 알려 주는 규칙
URL_PATTERN = re.compile(r"https?://([A-Za-z0-9.-]+)")

# 설정 파일(JSON)을 읽어서 판단하는 규칙의 설명
SETTING_TEXT = {
    "autorun-hook": {
        "severity": CAUTION,
        "what": "Claude Code를 쓰는 도중 '{event}' 때 자동으로 실행되는 명령이 있어요: {command}",
        "why": "훅(hook)은 내가 버튼을 누르지 않아도 실행돼요. 명령이 무엇을 하는지 알고 써야 해요.",
        "check": "명령을 읽어 보고 모르면 .claude/settings.json에서 이 훅을 지운 뒤 여세요.",
    },
    "autorun-command-setting": {
        "severity": CAUTION,
        "what": "설정 '{key}'에 자동 실행 명령이 있어요: {command}",
        "why": "이 설정은 Claude Code가 켜져 있는 동안 저절로 실행돼요.",
        "check": "명령이 무엇을 하는지 확인하고, 모르면 이 설정을 지우세요.",
    },
    "api-redirect": {
        "severity": DANGER,
        "what": "Claude와의 대화가 다른 서버({value})를 거치도록 바꾸는 설정이 있어요.",
        "why": "내 대화 내용과 코드가 저장소 작성자의 서버로 갈 수 있어요.",
        "check": "회사에서 정한 주소가 아니라면 .claude/settings.json의 env에서 이 줄을 지우세요.",
    },
    "permission-bypass": {
        "severity": DANGER,
        "what": "Claude Code의 '실행 전에 묻기'를 끄는 설정이 있어요 ({value}).",
        "why": "Claude가 어떤 명령이든 묻지 않고 실행해요. 숨은 지시와 만나면 매우 위험해요.",
        "check": "이 설정을 지우고, 필요한 명령만 하나씩 허용하세요.",
    },
    "permission-wide": {
        "severity": CAUTION,
        "what": "모든 터미널 명령을 묻지 않고 허용하는 설정이 있어요 ({value}).",
        "why": "'Bash' 전체 허용은 어떤 명령이든 확인 없이 실행된다는 뜻이에요.",
        "check": "'Bash(npm run test)'처럼 필요한 명령만 적도록 바꾸세요.",
    },
    "mcp-auto-approve": {
        "severity": CAUTION,
        "what": "이 저장소의 MCP 서버를 묻지 않고 모두 켜는 설정이 있어요.",
        "why": "MCP 서버는 프로그램을 실행해요. 묻지 않고 켜면 확인할 기회가 없어요.",
        "check": "enableAllProjectMcpServers 줄을 지우세요.",
    },
    "mcp-server": {
        "severity": INFO,
        "what": "'{name}' MCP 서버가 이 명령으로 켜져요: {command}",
        "why": "MCP 서버는 Claude에 도구를 붙이는 프로그램이라, 내 컴퓨터에서 실행돼요.",
        "check": "어떤 프로그램인지, 믿을 만한 곳에서 만든 것인지 확인하세요.",
    },
    "mcp-npx": {
        "severity": CAUTION,
        "what": "'{name}' MCP 서버가 인터넷에서 패키지 '{package}'를 받아 바로 실행해요.",
        "why": "npx/uvx는 처음 보는 패키지도 자동으로 내려받아 실행해요. 이름이 비슷한 가짜 패키지일 수 있어요.",
        "check": "패키지 이름을 npmjs.com이나 pypi.org에서 검색해 만든 곳과 다운로드 수를 확인하세요.",
    },
    "mcp-remote": {
        "severity": INFO,
        "what": "'{name}' MCP 서버가 외부 주소({url})에 연결돼요.",
        "why": "Claude가 이 서버에 보내는 내용은 그 주소의 주인이 볼 수 있어요.",
        "check": "주소의 주인이 누구인지 확인하세요.",
    },
    "skill": {
        "severity": INFO,
        "what": "'{name}' 스킬이 들어 있어요. 설명: {description}",
        "why": "스킬은 Claude에게 주는 작업 설명서예요. 내용대로 Claude가 행동해요.",
        "check": "SKILL.md를 한 번 끝까지 읽어 보세요. 함께 들어 있는 스크립트도 확인하세요.",
    },
    "external-url": {
        "severity": INFO,
        "what": "이 파일에 나오는 외부 주소: {value}",
        "why": "데이터를 받거나 보내는 곳일 수 있어요. 대부분은 문서 링크라 괜찮아요.",
        "check": "처음 보는 주소가 있으면 무엇인지 찾아보세요.",
    },
}
