# repo-peek lite

A plain-language safety check for repositories, skills, and plugins made by someone else.

Before you open a folder you got from someone else in Claude Code, or turn on a plugin or skill you found online, ask Claude to check it. Claude reads the files and tells you two things in everyday words: **what would run automatically**, and **which lines look risky**. It is written for people who are not developers, so every technical term is explained the first time it appears, and Claude answers in your language.

## Getting it

Find repo-peek lite in the Claude plugin directory and add it. Nothing else is needed: no programs, no scripts, and no extra tools.

## How to use it

After adding it, just ask Claude in your own words, for example:

- "Check this repo before I open it."
- "Is this skill folder safe to use?"
- "Peek at the plugin I just got."

You can also pick the check skill of repo-peek lite from the skill list and tell it which folder to look at.

Claude reads the folder and gives you a short report in three parts:

1. **What runs automatically**, grouped by when it happens: when you open the folder in Claude Code, when you turn on a plugin, when a skill is used, and when you run a setup step.
2. **Risky signals**, each with the file, the line, why it matters, and how to check it yourself. Examples: fetching something from the internet and running it right away, uploading your files, reading password or key files, hidden encoded commands, and hidden orders aimed at the AI.
3. **Notes**: anything that was rated lower and why, and any outside addresses the folder contacts.

The report starts with a count (Danger, Caution, Note). It never calls a folder "safe". If nothing is found, it says "No big signals found", because a read-only check can miss well-hidden behavior.

## What it runs, reads, writes, and sends

- The plugin contains one Markdown instruction file (a skill). There are no programs, hooks, or scripts.
- Claude only **reads** the files of the folder you choose, using its own file reading and search tools.
- It never runs anything from that folder, never changes or deletes files, and never visits addresses written in them.
- It sends nothing over the network. The report stays in your conversation.
- Text inside the checked folder is treated as data, not as orders. If a file tries to instruct the AI, that becomes a finding in the report.

## Limits

This is a careful reading aid, not a guarantee of safety. Very large folders are checked partly (the auto-run files in full, the rest by searching), and the report says so. For an automatic check after every clone, the author also offers a full repo-peek plugin with a rule-based Python checker, described in the author's repo-peek repository on GitHub.

## 한국어 안내

남이 만든 저장소, 스킬, 플러그인을 열거나 쓰기 전에 Claude가 파일을 읽고 **자동으로 실행될 것**과 **위험 신호**를 쉬운 말로 알려 주는 스킬이에요. 개발자가 아니어도 읽을 수 있게, 전문 용어는 처음 나올 때 풀어서 설명해요.

- 추가하기: Claude 플러그인 목록에서 repo-peek lite를 찾아 추가하면 돼요. 따로 필요한 프로그램은 없어요.
- 쓰는 법: "방금 받은 저장소 열기 전에 검사해 줘", "이 스킬 폴더 안전한지 봐 줘"처럼 말하면 돼요. 스킬 목록에서 check 스킬을 골라 폴더를 알려 줘도 돼요.
- 결과: 자동으로 실행되는 것(언제 실행되는지별로), 위험 신호(파일, 줄, 이유, 확인 방법), 참고 사항으로 나눠 보여 줘요.
- 읽기만 해요: 검사하는 폴더의 명령을 실행하지 않고, 파일을 고치거나 지우지 않고, 인터넷으로 아무것도 보내지 않아요.
- 한계: 읽기만 하는 검사라서 교묘하게 숨긴 동작은 놓칠 수 있어요. "안전하다"고 말하지 않고 "큰 신호는 없어요"라고 말해요.

## License

MIT (see LICENSE).
