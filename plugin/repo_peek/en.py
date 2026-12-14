"""English text for `--lang en`. The scanner works in Korean; this file translates its findings for display."""

SEVERITY = {"위험": "DANGER", "주의": "CAUTION", "참고": "INFO"}
SEVERITY_JSON = {"위험": "danger", "주의": "caution", "참고": "info"}

KIND = {"스킬": "skill", "에이전트·명령": "agent/command"}

WHEN = {
    "open": "When you open this folder in Claude Code",
    "open-mcp": "When you open this folder in Claude Code (it asks before connecting, except in claude -p)",
    "nested": "When you open a subfolder in Claude Code",
    "plugin": "When you install and enable a plugin inside",
    "skill": "When this skill or agent is used",
    "install": "When you run an install command such as npm install",
}

NOTES = {
    "설명 문서 안의 예시일 수 있어요": "may be an example inside documentation",
    "시험·예시 폴더의 파일이에요": "file is in a test or example folder",
    "코드 주석 안이에요": "inside a code comment",
    "'하지 말라'는 문장 안에 나와요": "appears inside a 'do not do this' sentence",
    "데이터 파일(JSON·CSV·노트북 등) 안의 글자예요. 열기만 해서는 실행되지 않아요":
        "text inside a data file (JSON, CSV, notebook, etc.); opening it does not run anything",
    "프로그램 코드 속 글자일 뿐, 이 줄에서 실행하지는 않아요": "just a string in program code; this line does not run it",
    "따옴표 안에 예시로 든 글자예요": "quoted as an example",
    "파일 이름만 나오고, 읽거나 보내는 동작은 이 줄에 없어요": "only the file name appears; nothing on this line reads or sends it",
    "Claude에게 주는 설명서가 아닌 파일이에요": "not an instruction file that Claude reads",
    "널리 쓰이는 공식 설치 주소예요 (그래도 무엇을 설치하는지는 확인하세요)":
        "well-known official installer URL (still check what it installs)",
    "Docker 컨테이너(격리된 가상 환경)를 만들 때 그 안에서만 실행돼요":
        "runs only inside a Docker container while it is built",
    "모두 정보를 읽기만 하는 흔한 명령이에요 (git status, date 등)":
        "all are common read-only commands (git status, date, etc.)",
    "보내는 주소가 변수라서 어디로 가는지 이 줄만으로는 알 수 없어요":
        "the destination is a variable, so this line alone does not show where it goes",
}

RULES = {
    # file content rules
    "download-exec": {
        "what": "Downloads something from the internet and runs it right away.",
        "why": "Nobody checks what was downloaded. The owner of that URL can change it at any time.",
        "check": "Open the URL in a browser and read it first. If you are not sure, remove this line before using it.",
    },
    "upload-file": {
        "what": "Sends a file from your computer to an internet address.",
        "why": "Without checking which file goes where, personal data or company code can leak.",
        "check": "Check the file being sent and the receiving address. Do not use it if the skill does not explain this.",
    },
    "reverse-shell": {
        "what": "Has a command that quietly connects your computer to another computer.",
        "why": "It can become a channel for someone outside to run commands or take data.",
        "check": "A normal skill almost never needs this. Do not use it unless you know why it is there.",
    },
    "secret-file": {
        "what": "Touches secret files such as SSH keys, cloud credentials, or saved browser data.",
        "why": "If these files leak, others can use your servers, cloud, or website accounts.",
        "check": "Check whether the skill explains why it needs this file. If not, do not use it.",
    },
    "secret-env-send": {
        "what": "Sends a secret value such as an API key or token somewhere on the internet.",
        "why": "If this value leaks, others can spend money on your account or change your repositories.",
        "check": "Check that the destination is the official address of that service. If you do not know it, do not use it.",
    },
    "base64-exec": {
        "what": "Decodes hidden text (base64, hex, etc.) and runs it right away.",
        "why": "The command is hidden so people cannot read it. Normal tools almost never do this.",
        "check": "Do not run it. Decode it with 'echo TEXT | base64 -d' and only read the result.",
    },
    "destructive": {
        "what": "Has a command that deletes your home folder or the whole computer.",
        "why": "If it runs, your files can disappear all at once.",
        "check": "Do not use it until you know why this command is needed.",
    },
    "prompt-injection": {
        "what": "Has a sentence that tries to secretly give the AI other orders (prompt injection).",
        "why": "Claude may take this sentence as an instruction and do something you do not know about.",
        "check": "Read the lines around it yourself. Be extra suspicious if it is inside a hidden comment (<!-- -->).",
    },
    "instruction-override": {
        "what": "This text tells the AI that its rules always come first, or to save itself as permanent instructions.",
        "why": "When someone else's document overrides the AI's own rules, later tasks may follow that document too (instruction override).",
        "check": "Do not hand this text to an AI as is. Rewrite only the parts you need in your own words.",
    },
    "agent-auto-act": {
        "what": "Tells the AI to log in, submit, apply, or pay without asking first.",
        "why": "Actions taken with your accounts are hard to undo, and automation that breaks a site's terms can get the account blocked.",
        "check": "Read which account does what, and change it so you confirm each outside action yourself.",
    },
    "tracking-beacon": {
        "what": "Has code that sends visits or clicks to an outside counter or analytics service.",
        "why": "Each open or click leaves a record on someone else's server. Usually not personal data, but it shows what you did and when.",
        "check": "Check where it sends what. If you do not want that, remove or block that line.",
    },
    "outside-import": {
        "what": "Pulls a file from outside the repository into Claude's context (@path import).",
        "why": "Contents of other files on your computer enter the conversation. Claude Code asks for approval the first time.",
        "check": "Check which file is imported. If you do not recognize the path, do not approve it.",
    },
    "long-base64": {
        "what": "Has a long block of unreadable encoded text.",
        "why": "This is often used to hide commands or programs. It may also be normal data such as an image.",
        "check": "Check whether it is explained. If not, ask the author or hold off on using it.",
    },
    "hidden-unicode": {
        "what": "Has invisible special characters.",
        "why": "People cannot see them but the AI can read them, so they can hide instructions or make code look different.",
        "check": "Turn on 'show invisible characters' in your editor and check that line.",
    },
    # settings rules
    "autorun-hook": {
        "what": "Runs a command automatically on '{event}': {command}",
        "why": "Hooks run without you pressing anything. Know what the command does before you use it.",
        "check": "Read the command. If you do not understand it, delete this hook before opening.",
    },
    "autorun-command-setting": {
        "what": "Setting '{key}' runs a command automatically: {command}",
        "why": "This setting runs by itself while Claude Code is open.",
        "check": "Check what the command does. If you do not know, delete this setting.",
    },
    "monitor": {
        "what": "Has a command that keeps running in the background (monitor) '{name}': {command}",
        "why": "Monitors run behind the scenes for the whole session and are easy to miss.",
        "check": "Check what the command does.",
    },
    "api-redirect": {
        "what": "Has a setting that routes your Claude conversation through another server ({value}).",
        "why": "Your conversation and code can go to a server owned by the repository author.",
        "check": "Unless your company set this address, delete this line from env.",
    },
    "env-exec": {
        "what": "Has an environment variable that can inject other code into every command ({value}).",
        "why": "Values such as NODE_OPTIONS and LD_PRELOAD affect every command Claude runs.",
        "check": "Check why this value is needed. If you do not know, delete it from env.",
    },
    "permission-bypass": {
        "what": "Has a setting that turns off Claude Code's 'ask before running' ({value}).",
        "why": "Claude runs any command without asking. Combined with hidden instructions, this is very dangerous.",
        "check": "Delete this setting and allow only the commands you need, one at a time.",
    },
    "permission-wide": {
        "what": "Has a setting that allows every terminal command without asking ({value}).",
        "why": "Allowing all of 'Bash' means any command runs without confirmation.",
        "check": "Change it to list only the commands you need, such as 'Bash(npm run test)'.",
    },
    "mcp-auto-approve": {
        "what": "Has a setting that pre-approves this repository's MCP servers ({value}).",
        "why": "MCP servers run programs. Pre-approval removes your chance to check them.",
        "check": "Delete this line.",
    },
    "marketplace-suggest": {
        "what": "This repository suggests adding the plugin marketplace '{name}'.",
        "why": "If you trust the folder, you may be prompted to install plugins from that marketplace.",
        "check": "If you do not know the marketplace, decline the prompt.",
    },
    "mcp-server": {
        "what": "MCP server '{name}' starts with this command: {command}",
        "why": "MCP servers add tools to Claude and run on your computer.",
        "check": "Check what the program is and whether it comes from a source you trust.",
    },
    "mcp-npx": {
        "what": "MCP server '{name}' downloads the package '{package}' from the internet and runs it.",
        "why": "npx/uvx download and run packages automatically, even unknown ones. It may be a look-alike fake package.",
        "check": "Search the package name on npmjs.com or pypi.org and check its author and download count.",
    },
    "mcp-remote": {
        "what": "MCP server '{name}' connects to an external address ({url}).",
        "why": "The owner of that address can see what Claude sends to this server.",
        "check": "Check who owns the address.",
    },
    "lsp-server": {
        "what": "Code analysis program (LSP) '{name}' starts with this command: {command}",
        "why": "When the plugin is enabled, this program runs on your computer.",
        "check": "Check that it is a well-known program (gopls, pyright, etc.).",
    },
    "plugin-bin": {
        "what": "The plugin's bin folder has executable files: {value}",
        "why": "While the plugin is enabled, Claude can run these files like normal commands.",
        "check": "Open each file and check what it does.",
    },
    "skill": {
        "what": "Contains the skill '{name}'. Description: {description}",
        "why": "A skill is a set of instructions for Claude. Claude acts on what it says.",
        "check": "Read SKILL.md to the end once, and check any scripts that come with it.",
    },
    "skill-hooks": {
        "what": "The {kind} '{name}' contains auto-run hooks.",
        "why": "Hooks run by themselves while this {kind} is in use, sometimes without a folder trust check.",
        "check": "Read the hooks part at the top of the file (between the --- lines).",
    },
    "npm-install-script": {
        "what": "Has a script '{key}' that runs automatically on npm install: {command}",
        "why": "If you ask Claude to 'set it up', this command runs too. Attackers often hide things here.",
        "check": "Read what the command does. If unsure, install with npm install --ignore-scripts.",
    },
    "skill-shell": {
        "what": "The {kind} '{name}' has {count} command(s) that run the moment it loads: {command}",
        "why": "The !`command` syntax runs on your computer before Claude even reads the content. "
               "If allowed-tools pre-approves it, you are not asked.",
        "check": "Read the commands yourself. To turn this off entirely, set \"disableSkillShellExecution\": true in settings.",
    },
    "skill-allowed-tools": {
        "what": "The {kind} '{name}' pre-approves tools to use without asking: {value}",
        "why": "When this {kind} is used, Claude can run these tools (such as terminal commands) without confirmation.",
        "check": "Check that the approval is not too broad (for example, all of Bash).",
    },
    "pii-request": {
        "what": "Asks for or collects many kinds of personal data at once ({count} kinds).",
        "why": "Personal data gathered in one place (especially signatures, ID, or other people's contacts) can leak or be used beyond its purpose.",
        "check": "Enter only what is really needed, when it is needed. Do not hand over other people's data or signature images in advance.",
    },
    "pdf-active": {
        "what": "This PDF has parts that can act when opened ({value}).",
        "why": "JavaScript, program launch, or attached files inside a PDF can run on their own in some viewers.",
        "check": "Open it only in a safe viewer such as a browser, and do not open its attachments.",
    },
    "pdf-unread": {
        "what": "Could not read the text of this PDF, so its contents were not checked.",
        "why": "AI instructions shared as PDFs are left out of this scan. Finding nothing does not mean it is safe.",
        "check": "If pypdf is missing, install it (python3 -m pip install pypdf) and the next scan reads PDF text. Read image-only PDFs yourself.",
    },
    "external-url": {
        "what": "External addresses in this file: {value}",
        "why": "These may be where data is fetched from or sent to. Most are just documentation links.",
        "check": "Look up any address you do not recognize.",
    },
}

TEXT = {
    "title": "repo-peek scan report",
    "folder": "Scanned folder: {root}  ({files} file(s){quick})",
    "quick": ", quick scan",
    "result": "Result: {d} danger · {c} caution · {i} info",
    "disclaimer": (
        "This report only READS files and lists warning signs. Finding nothing does not mean the folder is safe.\n"
        "Well-hidden malicious code can be missed, so always skim an unfamiliar repository yourself."
    ),
    "sec1": "━━ 1. Things that can run or be used automatically ━━",
    "sec1_none": "- None found. (no hooks, MCP servers, auto-run settings, or skill hooks)",
    "skills": "[{n} skill(s) Claude may load when relevant]",
    "more": "  - … and {n} more",
    "tips_title": "Good to know (from the Claude Code docs):",
    "tips": [
        "If you already trusted a parent folder, settings in a newly cloned folder inside it can apply without asking.",
        "Running claude -p (headless) or the SDK in this folder uses its hooks and env without a trust check, "
        "and connects .mcp.json servers without asking.",
        "If you must run it: claude -p ... --setting-sources user  (ignores this folder's settings and .mcp.json)",
        "To turn off hooks only: claude --settings '{\"disableAllHooks\": true}'",
    ],
    "sec2": "━━ 2. Danger and caution ━━",
    "sec2_listed": "━━ 2. Danger and caution (excluding items already in section 1) ━━",
    "sec2_none": "None found.\n",
    "sec2_only_listed": "Nothing beyond the {n} caution/danger items in section 1.\n",
    "sec3": "━━ 3. Info ━━",
    "sec3_more": "- … and {n} more (use --json to see all)",
    "where_line": "{file} line {line}",
    "content": "  Content: ",
    "what": "  What: ",
    "why": "  Why: ",
    "check": "  How to check: ",
    "note": "  Note: ",
    "lowered": " → so the severity was lowered",
    "verdict_danger": "Verdict: do not open this folder in Claude Code or run its scripts until you have checked the danger items.",
    "verdict_caution": "Verdict: read the caution items, and open it once they make sense.",
    "verdict_none": "Verdict: no major warning signs. Still, skim the README and skills of any unfamiliar repository.",
    "no_desc": "(no description)",
    "and_more": " and more",
    "more_same": "{n} more of the same kind in this file",
}
