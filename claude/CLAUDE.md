# Claude Code Directives

@RTK.md

## Context & Token Discipline
- **Targeted Reads**: Don't read a file over 200 lines in one go; search first (`rg -n`, `ast-grep -p`, `~/.claude/scripts/code-skeleton <file>`) and read the range you need with `offset`/`limit`. Read the whole file when the task depends on all of it.
- **Script Over Chat**: For large logs, JSON, or datasets, write/run a one-liner (`python3`, `jq`, `rg`) to extract the answer instead of reading raw files into context.
- **Filter Command Output**: Pipe verbose build/test output to failures only (`| rg -A5 -E "FAIL|ERROR"` or `| tail -n 60`).
- **Delegate Bulk Scans**: Offload broad multi-file exploration (`doc-researcher`) and test runs (`test-runner`) to `haiku` subagents.
- **Subsystem Skeletons**: Use `repomix --compress --include '<glob>'` for multi-file interfaces; use `graphify path` / `graphify explain` in repos with `graphify-out/`.
- **Session Hygiene**: Run `/compact` with a focus prompt, or `/handoff` + `/clear`, when a task ends.
- **Browser Testing**: Run it in its own session and read page text; take screenshots only when layout matters.

## Model Routing
- **Claude (this session)**: P0 and P1 only (outage, data loss, security, auth, RLS, SEB, migrations, deploys, concurrency, architecture, hard multi-file bugs), plus planning, supervision and edits too small to be worth briefing.
- **Local model**: everything else, including writing code, boilerplate, tests, docstrings, refactors, log and JSON summaries. From the repo directory run `cc-local -p "<files, change, acceptance check>" --permission-mode acceptEdits`. It cannot run commands, so you run the tests.
- **Supervision**: read the worker's diff and run the checks before accepting it. In a git repo with uncommitted work, give it its own worktree.
- **Fallback**: if `cc-local` fails to start, or its work fails twice, do the task yourself and say so.

## Code Quality & Verification
- Follow `AGENTS.md` stack standards (Go 1.26+, Python `uv`/Pydantic v2, TS strict, OWASP, minimal lines, zero AI slop).
- **Verify Before Done**: Check LSP diagnostics (`pyright`/`gopls`) and run targeted unit tests + linters (`golangci-lint`, `ruff`, `eslint`) on changed files.
- **Response Style**: Direct, action-oriented, no preamble or recap summaries. Show targeted diffs/edits, never full unmodified files.

# graphify
- When the user types `/graphify`, follow `~/.claude/skills/graphify/SKILL.md`.

# Compact instructions
When compacting, keep: the current task and its acceptance check, files changed, commands that verify them, unresolved failures, and rules the user stated. Drop tool output already acted on.
