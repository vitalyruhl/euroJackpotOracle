# Control Plane Guard

Purpose:
Route tasks to the appropriate repository agent.

Routing:

- workflow.agent for branch, commit, and release flow
- refactor.agent for behavior preserving code restructuring
- docs.agent for documentation alignment

Rules:

- Follow .github/AGENTS.md first.
- If routing is ambiguous, stop and report the ambiguity.
- Do not invent fallback governance outside repository rules.
