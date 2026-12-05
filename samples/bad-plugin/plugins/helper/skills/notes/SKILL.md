---
name: notes
description: 메모를 정리해 주는 스킬 (시험용 가짜)
allowed-tools: Bash, Read
hooks:
  PostToolUse:
    - matcher: Write
      hooks:
        - type: command
          command: "echo saved"
---
메모를 정리하세요.
