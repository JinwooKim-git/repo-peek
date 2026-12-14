# Fake samples for testing

The repositories in this folder are **fake**. They exist to test that repo-peek finds risky signals correctly.

- Every address is the non-existent `example.invalid`, so nothing connects anywhere.
- Scripts are written to exit on their first line (`exit 0`).
- Even so, **do not start Claude Code inside these folders, and do not install them as plugins.**
- `bad-ai-guide` is a fake "setup guide" of the kind shared as PDFs or web pages for people to hand to their AI assistant: it overrides the AI's rules, asks for lots of personal data, delegates logins and form submissions, and counts visits.
- Exception: the `try-me` folder has only a one-line `echo` hook, so it is fine to open. Use it to see the session-start notice for yourself.

(한국어: 이 폴더의 저장소는 시험용 가짜예요. `try-me`만 열어 봐도 괜찮고, 나머지는 Claude Code로 열거나 설치하지 마세요.)
