# Claude Code Directives

@RTK.md

## Context & Token Discipline
- **Targeted Reads**: Over 200 lines, search first (`rg -n`, `ast-grep -p`, `~/.claude/scripts/code-skeleton <file>`) then read the range with `offset`/`limit`. Read whole only when the task depends on all of it.
- **Script Over Chat**: Large logs/JSON/datasets — run a `python3`/`jq`/`rg` one-liner to extract the answer, never read raw into context.
- **Filter Output**: Pipe builds/tests to failures only (`| rg -A5 -E "FAIL|ERROR"` or `| tail -n 60`).
- **Delegate Bulk Work**: Broad multi-file scans (`doc-researcher`) and test runs (`test-runner`) go to `haiku` subagents.
- **Skeletons**: `repomix --compress --include '<glob>'` for multi-file interfaces; `graphify path`/`explain` where `graphify-out/` exists.
- **Session Hygiene**: `/compact` with a focus prompt, or `/handoff` + `/clear`, when a task ends. Browser testing in its own session; read page text, screenshot only when layout matters.

## Model Routing
Tier 3 (this session) is for P0/P1 only — outage, data loss, security, auth, RLS, migrations, deploys, concurrency, architecture, hard multi-file bugs — plus planning, supervision, and edits too small to brief. Everything else goes to the local model: `cc-local -p "<files, change, acceptance check>" --permission-mode acceptEdits` from the repo directory. It cannot run commands, so you run the tests; read its diff and verify before accepting. In a git repo with uncommitted work, give it its own worktree. If it fails to start or fails twice, do the task yourself and say so.

## Code Quality & Verification
- Follow `AGENTS.md` stack standards. Verify before done: LSP diagnostics (`pyright`/`gopls`) plus targeted tests and linters (`golangci-lint`, `ruff`, `eslint`) on changed files.
- **Response Style**: Direct, action-oriented, no preamble or recap. Show targeted diffs, never full unmodified files.

# Compact instructions
When compacting, keep: the current task and its acceptance check, files changed, commands that verify them, unresolved failures, and rules the user stated. Drop tool output already acted on.
