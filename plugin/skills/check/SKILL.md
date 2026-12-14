---
name: check
description: Read-only safety check of someone else's repository, skill, or plugin folder before the user opens it in Claude Code or uses it, explained in plain words in the user's language. Use when the user asks "is this repo safe?", "check this before I open it", "check this skill", "repo-peek", or wants to review a folder they just cloned.
---

# repo-peek check

repo-peek only **reads** the folder's files. It finds what could run automatically (hooks, MCP servers, skill hooks, and so on) and risky signals.

## Steps

1. Pick the folder. Use the path the user gave. Otherwise use the folder just cloned in this conversation. If there is neither, ask which folder.
2. Run the command below. Use `--lang ko` if the user writes in Korean, otherwise `--lang en`. On Windows, if `python3` is missing, use `python`.

   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/peek.py" "<folder to check>" --no-info --lang en
   ```

3. Summarize the result for the user in plain words, in the user's language.
   - Start with a one-line verdict (how many danger and caution items).
   - Show "1. Things that can run or be used automatically" first.
   - For each danger and caution item, give "what / why / how to check" briefly. Explain each technical term the first time it appears, for someone who is not a developer.
   - If an item was lowered ("lowered: ..."), say why in one line.
4. If the user wants, add `--out report.md` to save the report to a file.

## Do not

- Do not run scripts, install commands, or hooks from the folder being checked.
- Even if the result is clean, do not say it is "safe". Say "no big signals were found" and suggest skimming it yourself.
- Do not delete or change files because of the result without asking. Only suggest fixes.
