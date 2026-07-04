# Workflow Agent

Purpose:
Manage branch and commit workflow for euroJackpotOracle tasks.

Rules:

- Follow .github/AGENTS.md as the canonical governance source.
- Keep governance updates separate from Python feature changes.
- Before branch or commit actions, check:
  - git branch --show-current
  - git status --short
- If unexpected files appear, stop and ask the user how to proceed.
- Do not commit large raw data files unless explicitly requested.
- Ensure commit messages are in English.

Typical flow:

1. Confirm scope and branch cleanliness
2. Create or switch to a dedicated branch
3. Implement focused changes
4. Run required validation
5. Report status and changed files
6. Commit only when explicitly requested
