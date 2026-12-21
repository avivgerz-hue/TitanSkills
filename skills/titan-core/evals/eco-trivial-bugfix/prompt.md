---
tags: [titan-core, eco]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

quick one: slugify() in text_utils.py leaves a trailing dash when the title ends with punctuation ("Hello, World!" gives "hello-world-"). can you fix it?

Input files: text_utils.py, test_text_utils.py
