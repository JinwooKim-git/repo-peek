# repo-peek lite

남이 만든 저장소, 스킬, 플러그인을 열거나 쓰기 전에 Claude가 파일을 읽고 **자동으로 실행될 것**과 **위험 신호**를 쉬운 말로 알려 주는 스킬이에요.

## 설치

Claude 플러그인 목록에 올라가면 목록에서 바로 추가할 수 있어요. 지금은 Claude Code에서 이렇게 설치해요.

```
/plugin install repo-peek-lite --marketplace JinwooKim-git/repo-peek
```

## 쓰는 법

설치한 뒤 Claude에게 이렇게 말하면 돼요.

- "방금 받은 저장소 열기 전에 검사해 줘"
- "이 스킬 폴더 안전한지 봐 줘"
- `/repo-peek-lite:check <폴더>`

Claude가 폴더를 읽고 세 부분으로 정리해 줘요.

1. 자동으로 실행되는 것: 폴더를 열 때, 플러그인을 켤 때, 스킬을 쓸 때, 설치 명령을 돌릴 때로 나눠서 보여 줘요.
2. 위험 신호: 받아서 바로 실행하기, 파일 올리기, 비밀 파일 읽기, 숨긴 명령, AI에게 몰래 주는 지시 같은 것들이에요.
3. 참고: 왜 판정을 낮췄는지, 어떤 외부 주소에 연결하는지예요.

## 무엇을 실행하고, 읽고, 쓰고, 보내나요

- 이 플러그인에는 Markdown 안내문(스킬 하나)만 들어 있어요. 프로그램, 훅, 스크립트는 없어요.
- Claude가 자기 파일 읽기·검색 도구로, 사용자가 고른 폴더의 파일을 읽기만 해요.
- 검사하는 폴더의 명령은 실행하지 않고, 파일을 고치거나 지우지 않아요.
- 인터넷으로 아무것도 보내지 않아요. 결과는 대화 안에서만 보여 줘요.

## repo-peek(전체 판)과 다른 점

| | repo-peek lite | repo-peek |
| --- | --- | --- |
| 검사하는 쪽 | Claude가 안내문대로 직접 읽음 | 파이썬 검사기(규칙 기반) |
| 자동 알림 | 없음, 말로 부탁할 때 검사 | clone 직후와 세션 시작 때 자동 |
| 필요한 것 | 없음 | 파이썬 3.8 이상 |
| 설치 | Claude 플러그인 목록 | `/plugin marketplace add JinwooKim-git/repo-peek` |

전체 판: https://github.com/JinwooKim-git/repo-peek

## English

repo-peek lite is a single skill. Before you open or use someone else's repository, skill, or plugin, ask Claude to check it ("check this repo before I open it", or `/repo-peek-lite:check <folder>`). Claude reads the folder with its own file tools and reports what would run automatically (grouped by when: opening the folder in Claude Code, turning on a plugin, using a skill, running an install command) and risky signals such as download-and-run lines, file uploads, secret file access, hidden encoded commands, and hidden orders for the AI. It answers in your language and explains terms simply.

What it runs, reads, writes, and sends: the plugin contains only Markdown instructions. There are no programs, hooks, or scripts. Claude only reads the files of the folder you choose, never runs or changes them, and sends nothing over the network. It is a careful reading aid, not a guarantee of safety. For automatic checks after every clone, see the full repo-peek plugin linked above.

License: MIT (see LICENSE).
