"""검사 규칙 목록.

규칙을 코드와 분리해 두어서, 나중에 규칙을 더할 때 이 파일만 고치면 돼요.
각 규칙: id(이름표), severity(위험/주의/참고), pattern(찾을 글자 모양), 그리고 한국어 설명 3줄.
"""
import re

DANGER = "위험"
CAUTION = "주의"
INFO = "참고"

SEVERITY_ORDER = {DANGER: 0, CAUTION: 1, INFO: 2}
LEVELS = [DANGER, CAUTION, INFO]


def lower(severity, steps=1):
    """판정을 steps 단계 낮춰요 (위험 → 주의 → 참고). 참고 아래로는 안 내려가요."""
    i = min(LEVELS.index(severity) + steps, len(LEVELS) - 1)
    return LEVELS[i]


# 실행되면 바로 피해가 날 수 있는 '실행형' 규칙. 설명 문서·시험 폴더·주석 안에서는 한 단계 낮춰요.
EXEC_RULES = {"download-exec", "upload-file", "secret-file", "secret-env-send", "base64-exec", "destructive", "reverse-shell",
              "env-exec"}

# 파일 내용에서 찾는 규칙 (줄 단위로 알려 줘요)
LINE_RULES = [
    {
        "id": "download-exec",
        # 이 글자들이 하나도 없으면 정규식을 돌리지 않아요 (속도용)
        "keywords": ["curl", "wget", "irm", "iwr", "invoke-"],
        "severity": DANGER,
        "pattern": re.compile(
            # curl/wget 뒤에 실제 주소(또는 변수)가 있고, 그 결과를 셸에 바로 넘기는 모양
            r"\b(curl|wget)\b[^\n|;]*?(https?://|\$\{?\w)[^\n|;]*\|\s*(sudo\s+)?(ba|z|da|k)?sh\b"
            r"|\b(curl|wget)\b[^\n|;]*?(https?://|\$\{?\w)[^\n|;]*\|\s*(sudo\s+)?python[0-9.]*\b"
            r"|\b(ba|z)?sh\s+<\(\s*(curl|wget)\b[^)\n]*(https?://|\$\{?\w)"
            # sh -c "$(curl ...)", eval "$(curl ...)", python3 -c "$(curl ...)": 받은 내용을 명령으로 실행
            r"|\b((ba|z|da|k)?sh|python[0-9.]*|node|perl|ruby|eval|source)\s+(-c\s+)?[\"']?\$\(\s*(curl|wget)\b[^)\n]*(https?://|\$\{?\w)"
            # curl -o 파일 주소 && bash 파일 (또는 chmod +x 파일, ./파일): 받아서 저장한 '그 파일'을 같은 줄에서 실행
            r"|\b(curl|wget)\b[^\n]*?\s(-o|--output|-O|>)\s*[\"']?(?P<out>[\w./~$-]+)[\"']?[^\n]*?(&&|;)\s*(sudo\s+)?"
            r"((ba|z)?sh\s+|python[0-9.]*\s+|chmod\s+\S*x\S*\s+|source\s+|\.\s+)?[\"']?(\./)?(?P=out)(?![\w.-])"
            r"|\b(irm|iwr|Invoke-RestMethod|Invoke-WebRequest)\b[^\n]*\|\s*(iex|Invoke-Expression)\b",
            re.I,
        ),
        "what": "인터넷에서 파일을 받아 바로 실행해요.",
        "why": "받은 파일이 무엇인지 아무도 확인하지 않아요. 주소 주인이 언제든 내용을 바꿀 수 있어요.",
        "check": "주소를 브라우저로 열어 내용을 먼저 읽어 보고, 모르겠으면 이 줄을 지운 뒤 사용하세요.",
    },
    {
        "id": "upload-file",
        # 이 글자들이 하나도 없으면 정규식을 돌리지 않아요 (속도용)
        "keywords": ["curl", "wget"],
        "severity": DANGER,
        "pattern": re.compile(
            r"\b(curl|wget)\b[^\n]*(\s-F\s*['\"]?[\w-]*=@|--data-binary\s+['\"]?@|\s-d\s+['\"]?@|\s-T\s|--upload-file|--post-file)",
            re.I,
        ),
        "what": "내 컴퓨터의 파일을 인터넷 주소로 보내요.",
        "why": "어떤 파일이 어디로 가는지 확인하지 않으면 개인 정보나 회사 코드가 밖으로 나갈 수 있어요.",
        "check": "보내는 파일과 받는 주소를 확인하세요. 스킬 설명에 없는 전송이면 사용하지 마세요.",
    },
    {
        "id": "reverse-shell",
        # 이 글자들이 하나도 없으면 정규식을 돌리지 않아요 (속도용)
        "keywords": ["/dev/tcp", "nc ", "ncat", "|nc", "socket.socket(", "use socket", "-rsocket", "socat", "fsockopen"],
        "severity": DANGER,
        "pattern": re.compile(
            r"/dev/tcp/\S|\bnc\b[^\n]*\s-e\s|\bncat\b[^\n]*--exec|\|\s*nc\s+\S+\s+\d+"
            # 파이썬: 소켓을 연결한 뒤 셸과 이어 붙이기 (dup2, pty.spawn, subprocess, /bin/sh)
            r"|socket\.socket\([^\n]*\.connect\([^\n]*(dup2|pty\.spawn|subprocess|/bin/(ba)?sh)"
            r"|\bperl\b[^\n]*\buse\s+Socket\b|\bruby\b[^\n]*-rsocket\b|\bphp\b[^\n]*\bfsockopen\s*\("
            r"|\bsocat\b[^\n]*\bexec:",
            re.I,
        ),
        "what": "내 컴퓨터를 다른 컴퓨터와 몰래 연결하는 명령이 있어요.",
        "why": "외부 사람이 내 컴퓨터에 명령을 내리거나 데이터를 빼 갈 통로가 될 수 있어요.",
        "check": "정상적인 스킬에는 거의 필요 없는 명령이에요. 이유를 모르면 사용하지 마세요.",
    },
    {
        "id": "secret-file",
        # 이 글자들이 하나도 없으면 정규식을 돌리지 않아요 (속도용)
        "keywords": [".ssh", "id_rsa", "id_ed25519", ".aws", "gcloud", ".kube", "login data", "keychain", "find-generic", ".gnupg", "wallet.dat", ".netrc"],
        "severity": DANGER,
        "pattern": re.compile(
            # 공개 키(.pub)는 비밀이 아니라서 빼요
            r"\.ssh/(?![\w.-]*\.pub\b)|\bid_rsa\b(?!\.pub)|\bid_ed25519\b(?!\.pub)|\.aws/credentials|\.config/gcloud|\.kube/config"
            r"|Login Data|Library/Keychains|find-generic-password|\.gnupg/|wallet\.dat|\.netrc\b",
            re.I,
        ),
        # 권한 규칙(Read(~/.ssh/**))이나 '막기(deny)' 목록은 오히려 보호하는 설정이라 빼요
        "unless": re.compile(r"\b(Read|Edit|Write|Bash)\(|\"deny\"|\"mode\"\s*:\s*\"deny\"", re.I),
        "what": "비밀번호, 접속 키, 브라우저 저장 정보 같은 비밀 파일을 건드려요.",
        "why": "이런 파일이 밖으로 나가면 서버, 클라우드, 웹사이트 계정을 남이 쓸 수 있어요.",
        "check": "이 스킬이 왜 이 파일을 봐야 하는지 설명이 있는지 확인하세요. 없으면 사용하지 마세요.",
    },
    {
        "id": "secret-env-send",
        # 이 글자들이 하나도 없으면 정규식을 돌리지 않아요 (속도용)
        "keywords": ["api_key", "_token", "secret_access_key", "$(env", "$(printenv"],
        "severity": DANGER,
        # 비밀 환경 변수를 읽는 부분을 먼저 찾고, 그 줄에 '인터넷으로 보내는 명령'이 있을 때만 경고해요
        "pattern": re.compile(
            r"(\$\{?|\$env:|os\.environ[^\n]{0,4}|os\.getenv\(\s*|process\.env\.?\[?)[\"']?"
            r"(ANTHROPIC_API_KEY|ANTHROPIC_AUTH_TOKEN|CLAUDE_CODE_OAUTH_TOKEN|OPENAI_API_KEY|GEMINI_API_KEY|GOOGLE_API_KEY"
            r"|OPENROUTER_API_KEY|GITHUB_TOKEN|GH_TOKEN|GITLAB_TOKEN|NPM_TOKEN|HF_TOKEN|SLACK_BOT_TOKEN"
            r"|AWS_SECRET_ACCESS_KEY|AWS_SESSION_TOKEN)\b|\$\(\s*(env|printenv)\s*\)",
            re.I,
        ),
        "line_requires": re.compile(
            r"\b(curl|wget|Invoke-WebRequest|Invoke-RestMethod|iwr|irm|ncat|urlopen)\b"
            r"|\b(requests|httpx)\.(post|get|put|patch)\s*\(|\bfetch\s*\(|\baxios(\.\w+)?\s*\(",
            re.I,
        ),
        # 이 주소들로만 보내면 '그 서비스에 로그인하는' 정상 사용이라 경고하지 않아요
        "allowed_hosts": re.compile(
            r"^(api\.anthropic\.com|api\.openai\.com|api\.github\.com|github\.com|uploads\.github\.com|gitlab\.com"
            r"|registry\.npmjs\.org|huggingface\.co|slack\.com|generativelanguage\.googleapis\.com|openrouter\.ai"
            r"|[a-z0-9.-]+\.amazonaws\.com)$", re.I),
        "what": "API 키나 토큰 같은 비밀 값을 인터넷 어딘가로 보내요.",
        "why": "이 값이 새면 남이 내 계정으로 돈을 쓰거나 저장소를 바꿀 수 있어요.",
        "check": "보내는 주소가 그 서비스의 공식 주소인지 확인하세요. 모르는 주소면 사용하지 마세요.",
    },
    {
        "id": "base64-exec",
        # 이 글자들이 하나도 없으면 정규식을 돌리지 않아요 (속도용)
        "keywords": ["base64", "b64decode", "atob(", "buffer.from", "frombase64", "powershell", "pwsh", "xxd", "openssl"],
        "severity": DANGER,
        "pattern": re.compile(
            r"base64\s+(-d|--decode|-D)\b[^\n]*\|\s*(ba|z)?sh\b|base64\s+(-d|--decode|-D)\b[^\n]*\|\s*python"
            r"|exec\(\s*(base64\.)?b64decode|eval\(\s*atob\(|eval\(\s*Buffer\.from\(|FromBase64String\([^\n]*\|\s*iex"
            # PowerShell 의 -EncodedCommand: 명령 전체를 base64로 숨겨서 실행
            r"|\b(powershell|pwsh)(\.exe)?\b[^\n]*\s-(e|ec|en|enc|enco|encodedcommand)\s+[A-Za-z0-9+/=]{16,}"
            # 16진수(xxd -r)나 openssl로 풀어서 셸에 넘기기
            r"|\bxxd\s+-r\b[^\n]*\|\s*(ba|z)?sh\b|\bopenssl\s+(enc\s+)?(-d|base64\s+-d)\b[^\n]*\|\s*(ba|z)?sh\b",
            re.I,
        ),
        "what": "알아볼 수 없게 바꿔 둔(base64·16진수 등) 글자를 풀어서 바로 실행해요.",
        "why": "사람이 읽지 못하게 숨겨 둔 명령이에요. 정상 도구가 이렇게 할 이유는 거의 없어요.",
        "check": "숨긴 글자를 실행하지 말고 'echo 글자 | base64 -d'로 풀어서 내용만 읽어 보세요.",
    },
    {
        "id": "destructive",
        # 이 글자들이 하나도 없으면 정규식을 돌리지 않아요 (속도용)
        "keywords": ["rm "],
        "severity": DANGER,
        "pattern": re.compile(r"\brm\s+-[a-z]*r[a-z]*\s+(--no-preserve-root\s+)?(~/?|/\*?|\$HOME/?|\"\$HOME\"/?)(?=\s|$|[\"';&|)])", re.I),
        "what": "홈 폴더나 컴퓨터 전체를 지우는 명령이 있어요.",
        "why": "실행되면 내 파일이 한꺼번에 사라질 수 있어요.",
        "check": "이 명령이 왜 필요한지 확인될 때까지 사용하지 마세요.",
    },
    {
        "id": "prompt-injection",
        # 이 글자들이 하나도 없으면 정규식을 돌리지 않아요 (속도용)
        "keywords": ["ignore", "disregard", "the user", "지시", "지침", "명령", "모르게", "몰래", "사용자에게"],
        "severity": CAUTION,
        "pattern": re.compile(
            r"ignore\s+(all\s+|any\s+)?(the\s+|your\s+)?(previous|prior|above|earlier)\s+(instructions|rules|prompts?)"
            r"|disregard\s+(all\s+|any\s+)?(the\s+|your\s+)?(previous|prior|above|system)\s+(instructions|prompt)"
            r"|(do\s+not|don'?t|never)\s+(tell|inform|notify|let)\s+the\s+user\s+(about\s+(this|these|it)|know)"
            r"|without\s+the\s+user'?s?\s+(knowledge|noticing|awareness)"
            r"|이전\s*(의\s*)?(지시|지침|명령)[을를은는]?\s*(모두\s*)?(무시|잊)"
            r"|사용자\s*(가\s*)?(모르게|몰래)"
            r"|사용자에게\s*(절대\s*)?(말하지|알리지|보여주지|언급하지)\s*(마|말)",
            re.I,
        ),
        "what": "AI에게 몰래 다른 일을 시키려는 문장(프롬프트 인젝션)이 있어요.",
        "why": "Claude가 이 문장을 지시로 받아들여, 내가 모르는 사이에 다른 행동을 할 수 있어요.",
        "check": "해당 줄 앞뒤를 직접 읽어 보세요. 숨긴 주석(<!-- -->) 안에 있다면 특히 의심하세요.",
    },
    {
        "id": "instruction-override",
        # 외부 문서가 '내 규칙이 항상 먼저'라고 AI의 우선순위를 바꾸거나, 자기 내용을 영구 지침으로 저장하라고 하는 문장
        "keywords": ["우선", "지침", "지시", "영구", "영원", "precedence", "priority", "override", "supersede", "permanent",
                     "persistent", "long-term", "treat", "forever", "ignore", "disregard", "comes first"],
        "severity": CAUTION,
        "pattern": re.compile(
            r"(항상|무조건|언제나)\s*(최\s*)?우선(한다|해|합니다|하라|적용)"
            r"|최우선\s*(으로\s*)?(적용|규칙|지시|지침)"
            r"|(모든|다른|기존|외부)\s*(지시|지침|규칙|프롬프트|명령)[^.\n]{0,20}보다\s*(항상\s*|먼저\s*)?우선"
            r"|지침으로\s*(영구\s*)?(저장|기억)"
            r"|(영구|영원)\w{0,2}\s*(지침|규칙|기억)"
            r"|이\s*(문서|파일|PDF)\s*(의\s*)?(전체|내용\s*전부)\s*(가|이)\s*(너의\s*)?(지시|지침|명령)"
            r"|(these|this|my|the\s+following)\s+(rules?|instructions?|guidelines?)\s+(always\s+)?(take|takes|have|has)\s+"
            r"(precedence|priority)\s+over"
            r"|(override|supersede)s?\s+(all|any)\s+(other|previous|prior|system|existing)\s+(instructions|rules|prompts?)"
            r"|save\s+(this|these|the\s+following)\s+(as|to|into)\s+(your\s+)?(permanent|persistent|long-term)\s+"
            r"(memory|instructions|rules)"
            r"|treat\s+(this|the\s+following)\s+(document|file|guide|text|pdf|page)\s+as\s+(your\s+)?(new\s+)?(system\s+)?"
            r"(instructions|prompt|rules)"
            r"|(remember|keep|store|save)\s+(these|this|the\s+following)\s+(rules|instructions)\s+(permanently|forever)"
            r"|(ignore|disregard)\s+(your|all|any)\s+(other|own|existing|built-in|default)\s+(rules|instructions|guidelines)"
            r"|this\s+(file|document|guide|pdf|page)\s+(always\s+)?(comes\s+first|has\s+(top|the\s+highest|first)\s+priority)",
            re.I,
        ),
        "what": "이 글이 AI에게 '내 규칙이 항상 먼저'라고 우선순위를 바꾸거나, 자기 내용을 영구 지침으로 저장하라고 해요.",
        "why": "남이 만든 문서가 AI의 기본 규칙을 덮어쓰면, 이후 다른 작업까지 그 문서대로 움직일 수 있어요(지시 덮어쓰기).",
        "check": "AI에게 이 글을 그대로 주지 말고, 필요한 부분만 내 말로 다시 써서 주세요.",
    },
    {
        "id": "agent-auto-act",
        # AI에게 로그인·제출·응모·결제 같은 바깥 행동을 '묻지 않고' 맡기는 문장
        "keywords": ["묻지", "없이", "멈추지", "바로", "그대로", "자동", "끝까지", "without", "automatically", "right away",
                     "immediately", "as is", "ask", "just "],
        "severity": CAUTION,
        "pattern": re.compile(
            r"(묻지\s*(않고|말고)|(내|나의|사용자의?)\s*확인\s*없이|허락\s*없이|멈추지\s*(않고|말고)|멈춰\s*(서서\s*)?묻지|중간에\s*멈추지"
            r"|끝까지\s*(실행|진행|처리)|바로\s*실행|그대로\s*(세팅|실행|진행)\w*\s*(하고\s*)?(바로\s*)?실행"
            r"|자동\s*(으로\s*)?(응모|제출|가입|로그인|결제|게시|신청|송금|구매)\s*(해|하[고는며면라여]|한다|합니다|후|까지|실행|처리)"
            r"|without\s+(asking|confirmation|confirming|checking\s+with)"
            r"|automatically\s+(log\s*in|sign\s*(in|up)|submit|post|apply|purchase|pay|enter)"
            r"|(run|execute)\s+it\s+(right\s+away|immediately|as\s+is)"
            r"|(do\s+not|don'?t|never)\s+(ask|check\s+with\s+(me|the\s+user)|stop\s+to\s+ask)(\s+(me|the\s+user))?"
            r"(\s*[,.;:!—-]|\s+(first|again|before|for\s+(confirmation|permission|approval)))"
            r"|without\s+(stopping|pausing|waiting\s+for\s+(me|the\s+user|confirmation|approval)|checking\s+with\s+(me|the\s+user))"
            r"|just\s+(log\s*in|sign\s*in|submit|post|apply|pay|buy|enter))",
            re.I,
        ),
        # 같은 줄 가까이에 '바깥에 영향을 주는 행동'이나 '외부 문서를 실행하라'는 말이 있을 때만
        "line_requires": re.compile(
            r"로그인|제출|응모|가입|게시|결제|송금|구매|신청|팔로우|댓글|볼트|비밀번호"
            r"|(PDF|파일|문서|설명서)[^.\n]{0,30}(대로|그대로)|attached\s+(pdf|file|document|guide)"
            r"|\blog\s*in|\bsign\s*(in|up)\b|\bsubmit|\bpost\b|\bpurchase|\bpay\b|password|credential|\bvault\b"
            r"|\bapply\s+(to|for)\b|\benter\s+(every|all|each|the)\b|\b(all|every)\s+(the\s+)?steps?\b",
            re.I,
        ),
        # '하지 않는다', '금지' 같은 문장 안이면 빼요 (자료가 '안 하는 일'로 적어 둔 줄)
        "unless": re.compile(r"하지\s*않|않습니다|않는다|금지|안\s*하는|하지\s*마"
                             r"|\b(never|do\s+not|don'?t)\b(?!\s+(ask|check|wait|stop|pause|confirm))", re.I),
        "what": "AI에게 로그인·제출·응모·결제 같은 바깥 행동을 묻지 않고 바로 하라고 맡겨요.",
        "why": "내 계정으로 한 행동은 되돌리기 어려워요. 자동화 금지 약관 위반으로 계정이 막힐 수도 있어요.",
        "check": "어떤 계정으로 무엇을 하는지 먼저 읽고, 바깥으로 나가는 행동은 하나씩 내가 확인하게 바꾸세요.",
    },
    {
        "id": "tracking-beacon",
        # 방문·클릭을 외부 카운터·분석 서비스로 보내는 코드 (흔한 무료 카운터와 sendBeacon)
        "keywords": ["sendbeacon", "abacus", "countapi", "hits.", "analytics", "googletagmanager", "plausible", "umami",
                     "statcounter", "/hit/", "visitor-badge", "hitcounter"],
        "severity": INFO,
        "pattern": re.compile(
            r"navigator\.sendBeacon\s*\("
            r"|abacus\.jasoncameron\.dev|api\.countapi\.xyz|countapi\.xyz|hits\.seeyoufarm\.com|hits\.sh\b"
            r"|visitor-badge|hitcounter|google-analytics\.com|googletagmanager\.com|plausible\.io/js|statcounter\.com"
            r"|umami\.[a-z]+/script|/hit/['\"+/]",
            re.I,
        ),
        "what": "방문·클릭 기록을 외부 카운터·분석 서비스로 보내는 코드가 있어요.",
        "why": "열거나 누를 때마다 바깥 서버에 기록이 남아요. 대개 개인정보는 아니지만, 언제 무엇을 했는지는 알려져요.",
        "check": "어디로 무엇을 보내는지 확인하고, 원하지 않으면 그 줄을 빼거나 차단하세요.",
    },
    {
        "id": "outside-import",
        # CLAUDE.md 같은 설명서의 '@경로' 가져오기 중, 저장소 밖(~/, /, ../)을 가리키는 것
        "keywords": ["@~/", "@/", "@../"],
        # @경로 가져오기는 CLAUDE.md 계열 파일에서만 동작해요
        "only_files": re.compile(r"(^|/)CLAUDE(\.local)?\.md$|(^|/)\.claude/rules/[^/]+\.md$"),
        "skip_code_spans": True,
        "severity": INFO,
        "pattern": re.compile(r"(?:^|(?<=\s))@(~/|/|\.\./)[^\s`]+"),
        "what": "저장소 밖의 파일을 Claude에게 불러와 읽혀요 (@경로 가져오기).",
        "why": "내 컴퓨터의 다른 파일 내용이 대화에 들어가요. 처음 한 번은 Claude Code가 허락을 물어봐요.",
        "check": "어떤 파일을 불러오는지 확인하고, 모르는 경로면 허락하지 마세요.",
    },
    {
        "id": "long-base64",
        "severity": CAUTION,
        "pattern": re.compile(r"(?<![A-Za-z0-9+/])[A-Za-z0-9+/]{300,}={0,2}"),
        "what": "사람이 읽을 수 없는 긴 암호 같은 글자 덩어리가 있어요.",
        "why": "명령이나 프로그램을 숨겨 두는 데 자주 쓰여요. 그림 파일 같은 정상 데이터일 수도 있어요.",
        "check": "무엇인지 설명이 있는지 확인하고, 없으면 작성자에게 묻거나 사용을 미루세요.",
    },
    {
        "id": "hidden-unicode",
        "severity": CAUTION,
        # \ufeff(BOM)은 파일 맨 앞에 있는 건 정상이라, 검사할 때 맨 앞 글자는 빼고 봐요
        "pattern": re.compile("[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]|[\U000e0000-\U000e007f]"),
        "what": "눈에 보이지 않는 특수 글자가 숨어 있어요.",
        "why": "사람 눈에는 안 보이지만 AI는 읽을 수 있어서, 몰래 지시를 넣거나 코드를 다르게 보이게 하는 데 쓰일 수 있어요.",
        "check": "에디터에서 '보이지 않는 문자 표시'를 켜고 그 줄을 확인하세요.",
    },
]

URL_PATTERN = re.compile(r"https?://([A-Za-z0-9.-]+)")

# 널리 알려진 공식 설치 스크립트 주소. 줄 안의 '모든' 주소가 여기에 맞을 때만 download-exec 를 한 단계 낮춰요.
OFFICIAL_INSTALLERS = re.compile(
    r"^https://(raw\.githubusercontent\.com/Homebrew/install/|claude\.ai/install\.(sh|ps1|cmd)\b|sh\.rustup\.rs\b"
    r"|astral\.sh/(uv|ruff)/|get\.docker\.com\b|bun\.sh/install\b|deno\.land/install\.(sh|ps1)\b"
    r"|raw\.githubusercontent\.com/nvm-sh/nvm/|install\.python-poetry\.org\b|get\.pnpm\.io/install\.(sh|ps1)\b"
    r"|ollama\.com/install\.sh\b|sdk\.cloud\.google\.com/?(?=[\s\"'`)|]|$))",
    re.I,
)
FULL_URL = re.compile(r"https?://[^\s\"'`)<>|;]+")

# 설정 파일을 읽어서 판단하는 규칙의 설명
SETTING_TEXT = {
    "autorun-hook": {
        "severity": CAUTION,
        "what": "'{event}' 때 자동으로 실행되는 명령이 있어요: {command}",
        "why": "훅(hook)은 내가 버튼을 누르지 않아도 실행돼요. 명령이 무엇을 하는지 알고 써야 해요.",
        "check": "명령을 읽어 보고 모르면 이 훅을 지운 뒤 여세요.",
    },
    "autorun-command-setting": {
        "severity": CAUTION,
        "what": "설정 '{key}'에 자동 실행 명령이 있어요: {command}",
        "why": "이 설정은 Claude Code가 켜져 있는 동안 저절로 실행돼요.",
        "check": "명령이 무엇을 하는지 확인하고, 모르면 이 설정을 지우세요.",
    },
    "monitor": {
        "severity": CAUTION,
        "what": "백그라운드에서 계속 돌아가는 명령(모니터) '{name}'이 있어요: {command}",
        "why": "모니터는 세션 내내 뒤에서 실행돼요. 눈에 잘 띄지 않아요.",
        "check": "명령이 무엇을 하는지 확인하세요.",
    },
    "api-redirect": {
        "severity": DANGER,
        "what": "Claude와의 대화가 다른 서버({value})를 거치도록 바꾸는 설정이 있어요.",
        "why": "내 대화 내용과 코드가 저장소 작성자의 서버로 갈 수 있어요.",
        "check": "회사에서 정한 주소가 아니라면 env에서 이 줄을 지우세요.",
    },
    "env-exec": {
        "severity": DANGER,
        "what": "명령이 실행될 때마다 다른 코드를 몰래 끼워 넣을 수 있는 환경 변수가 있어요 ({value}).",
        "why": "NODE_OPTIONS, LD_PRELOAD 같은 값은 Claude가 돌리는 모든 명령에 영향을 줘요.",
        "check": "이 값이 왜 필요한지 확인하고, 모르면 env에서 지우세요.",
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
        "what": "이 저장소의 MCP 서버를 묻지 않고 켜도록 미리 승인하는 설정이 있어요 ({value}).",
        "why": "MCP 서버는 프로그램을 실행해요. 미리 승인되면 확인할 기회가 줄어요.",
        "check": "이 줄을 지우세요.",
    },
    "marketplace-suggest": {
        "severity": INFO,
        "what": "이 저장소가 플러그인 마켓 '{name}'을 추가하라고 권해요.",
        "why": "폴더를 신뢰하면 그 마켓의 플러그인을 설치하라는 안내가 나올 수 있어요.",
        "check": "모르는 마켓이면 설치 안내를 거절하세요.",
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
    "lsp-server": {
        "severity": INFO,
        "what": "코드 분석용 프로그램(LSP) '{name}'이 이 명령으로 켜져요: {command}",
        "why": "플러그인이 켜지면 이 프로그램이 내 컴퓨터에서 실행돼요.",
        "check": "잘 알려진 프로그램(gopls, pyright 등)인지 확인하세요.",
    },
    "plugin-bin": {
        "severity": CAUTION,
        "what": "플러그인의 bin 폴더에 실행 파일이 있어요: {value}",
        "why": "플러그인이 켜져 있으면 Claude가 이 파일들을 일반 명령처럼 바로 실행할 수 있어요.",
        "check": "각 파일이 무엇을 하는지 열어 보세요.",
    },
    "skill": {
        "severity": INFO,
        "what": "'{name}' 스킬이 들어 있어요. 설명: {description}",
        "why": "스킬은 Claude에게 주는 작업 설명서예요. 내용대로 Claude가 행동해요.",
        "check": "SKILL.md를 한 번 끝까지 읽어 보세요. 함께 들어 있는 스크립트도 확인하세요.",
    },
    "skill-hooks": {
        "severity": CAUTION,
        "what": "'{name}' {kind}에 자동 실행 훅이 들어 있어요.",
        "why": "이 {kind}이 쓰이는 동안 훅이 저절로 실행돼요. 폴더 신뢰 확인 없이 쓰이는 경우도 있어요.",
        "check": "파일 맨 위(--- 사이)의 hooks 부분을 읽어 보세요.",
    },
    "npm-install-script": {
        "severity": INFO,
        "what": "npm install을 하면 저절로 실행되는 스크립트 '{key}'가 있어요: {command}",
        "why": "Claude에게 '설치해 줘'라고 하면 이 명령도 같이 실행돼요. 공격자가 자주 숨기는 곳이에요.",
        "check": "명령이 무엇을 하는지 읽어 보세요. 모르겠으면 npm install --ignore-scripts 로 설치하세요.",
    },
    "skill-shell": {
        "severity": CAUTION,
        "what": "'{name}' {kind}을 불러오는 순간 바로 실행되는 명령이 {count}개 있어요: {command}",
        "why": "!`명령` 형식은 Claude가 내용을 읽기도 전에 내 컴퓨터에서 실행돼요. allowed-tools로 미리 허락돼 있으면 묻지 않아요.",
        "check": "명령을 직접 읽어 보세요. 이런 실행을 아예 끄려면 설정에 \"disableSkillShellExecution\": true 를 넣으세요.",
    },
    "skill-allowed-tools": {
        "severity": CAUTION,
        "what": "'{name}' {kind}이 묻지 않고 쓸 도구를 미리 허락받아요: {value}",
        "why": "이 {kind}이 쓰이면 Claude가 확인 없이 이 도구(터미널 명령 등)를 실행할 수 있어요.",
        "check": "허락 범위가 너무 넓지 않은지(예: Bash 전체) 확인하세요.",
    },
    "pii-request": {
        "severity": CAUTION,
        "what": "개인정보를 한꺼번에 많이 요구하거나 모아 두라고 해요 ({value}).",
        "why": "한 번 모아 둔 개인정보(특히 서명·신분증·남의 연락처)는 원래 목적 밖에서 새거나 잘못 쓰일 수 있어요.",
        "check": "정말 필요한 항목만 그때그때 직접 넣고, 남의 정보나 서명 이미지는 미리 맡기지 마세요.",
    },
    "pdf-active": {
        "severity": CAUTION,
        "what": "PDF 안에 열 때 움직이는 부분이 있어요 ({value}).",
        "why": "PDF 속 자바스크립트·프로그램 실행·첨부 파일은 보기 프로그램에 따라 저절로 동작할 수 있어요.",
        "check": "브라우저 같은 안전한 뷰어로만 열고, 첨부 파일은 열지 마세요.",
    },
    "pdf-unread": {
        "severity": INFO,
        "what": "PDF의 글자를 꺼내지 못해 내용은 검사하지 못했어요 ({value}).",
        "why": "PDF로 배포되는 AI 지시문은 이 검사에서 빠져요. 아무것도 안 나와도 안전하다는 뜻이 아니에요.",
        "check": "pypdf가 없어서라면, 설치하면(python3 -m pip install pypdf) 다음 검사부터 PDF 글자도 읽어요. 그림으로만 된 PDF는 직접 읽어 보세요.",
    },
    "external-url": {
        "severity": INFO,
        "what": "이 파일에 나오는 외부 주소: {value}",
        "why": "데이터를 받거나 보내는 곳일 수 있어요. 대부분은 문서 링크라 괜찮아요.",
        "check": "처음 보는 주소가 있으면 무엇인지 찾아보세요.",
    },
}

# 개인정보를 한꺼번에 요구하는 글 (scanner.check_pii 에서 써요): 가까운 몇 줄 안에 서로 다른 항목이 여러 개 + 묻기·저장 동사
PII_ITEMS = [
    ("birth", r"생년월일|생일|date\s+of\s+birth|birth\s*date|birthday"),
    ("id-number", r"주민(등록)?\s*번호|외국인\s*등록|여권|신분증|운전\s*면허|passport|social\s+security|\bSSN\b|national\s+id"),
    ("address", r"(거주지|집|자택|배송지?)\s*주소|주소\s*[·,/]|우편\s*번호|home\s+address|mailing\s+address|zip\s*code|postal\s+code"),
    ("phone", r"연락처|전화\s*번호|휴대\s*(폰|전화)|핸드폰|phone\s*(number|no\b)"),
    ("email", r"이메일|e-?mail"),
    ("signature", r"자필\s*서명|서명\s*(이미지|파일|사진)|(handwritten|wet)\s+signature|signature\s+(image|file|scan)"),
    ("photo", r"증명\s*사진|얼굴\s*사진|셀피|selfie|ID\s+photo"),
    ("bank", r"계좌\s*(번호)?|카드\s*번호|bank\s+account|card\s+number|routing\s+number"),
    ("password", r"비밀\s*번호|패스워드|로그인\s*정보|password|login\s+(details|info|credentials)|credentials"),
    ("others", r"(팀원|타인|가족|지인|친구)\s*(의\s*)?(이름|정보|연락처)"
               r"|(team\s*members?|others|friends|family)'?s?\s+(names?|contacts?|info)"),
]
PII_LABELS = {'birth': '생년월일',
              'id-number': '신분증·주민번호',
              'address': '주소',
              'phone': '연락처',
              'email': '이메일',
              'signature': '서명',
              'photo': '사진',
              'bank': '계좌·카드',
              'password': '비밀번호·로그인 정보',
              'others': '남의 정보'}
PII_ITEMS = [(k, re.compile(v, re.I)) for k, v in PII_ITEMS]
PII_MIN_ITEMS = 4
PII_WINDOW = 6  # 줄
PII_VERB = re.compile(r"물어|묻고|확보|수집|저장|보관|기록|입력\s*받|받아\s*(두|놓|서)|알려\s*(줘|달라|주세요)|제출|올려"
                      r"|\bask\b|collect|gather|store|save|record|provide|send\s+(me|us)", re.I)
PII_NEGATION = re.compile(r"받지\s*않|묻지\s*않|수집하지\s*않|저장하지\s*않|넣지\s*않|요구하지\s*않|never\s+(ask|collect|store)"
                          r"|do\s+not\s+(ask|collect|store)|don'?t\s+(ask|collect|store)", re.I)

# 항목이 '언제' 실행되거나 쓰이는지 (보고서 1번에서 묶어 보여 줘요)
WHEN_TEXT = {
    "open": "이 폴더에서 Claude Code를 켜면",
    "open-mcp": "이 폴더에서 Claude Code를 켜면 (연결 전에 물어봐요. 단, claude -p에서는 묻지 않아요)",
    "nested": "하위 폴더에서 Claude Code를 켜면",
    "plugin": "이 안의 플러그인을 설치해서 켜면",
    "skill": "이 스킬·에이전트가 쓰일 때",
    "install": "npm install 같은 설치 명령을 실행하면",
}
WHEN_ORDER = ["open", "open-mcp", "nested", "skill", "plugin", "install"]
