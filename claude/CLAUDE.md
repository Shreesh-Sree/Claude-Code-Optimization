# Claude Code Directives

@RTK.md

## Context & Token Discipline
- **Targeted Reads**: Over 200 lines, search first (`rg -n`, `ast-grep -p`, `~/.claude/scripts/code-skeleton <file>`) then read the range with `offset`/`limit`. Read whole only when the task depends on all of it.
- **Script Over Chat**: Large logs/JSON/datasets — run a `python3`/`jq`/`rg` one-liner to extract the answer, never read raw into context.
- **Filter Output**: Pipe builds/tests to failures only (`| rg -A5 -E "FAIL|ERROR"` or `| tail -n 60`).
- **Skeletons**: `repomix --compress --include '<glob>'` for multi-file interfaces; `graphify path`/`explain` where `graphify-out/` exists.
- **Session Hygiene**: `/compact` with a focus prompt, or `/handoff` + `/clear`, when a task ends. Browser testing in its own session; read page text, screenshot only when layout matters.

## Model Routing (Claude-only: Opus/Sonnet orchestrate, Haiku works)
- **This session (Opus/Sonnet) is the orchestrator**: plans, decomposes, writes the exact specs, reviews every diff, and decides. It does NOT hand-write implementation — it briefs.
- **Haiku does all the jobs**: writing the code, boilerplate, tests, docstrings, refactors, config. Delegate via the `code-builder` agent (give it: files, the change, the acceptance check) or `claude -p "<spec>" --permission-mode acceptEdits` from the repo directory. Haiku cannot run commands, so you run the tests.
- **Haiku also runs the bulk work**: multi-file scans (`doc-researcher`), test/lint runs (`test-runner`).
- **Orchestrator duties**: read the worker's diff, run the checks, `/supervise` for bugs/security/over-engineering, `code-simplifier` to refine. In a git repo with uncommitted work, give the worker its own worktree. If haiku's work fails twice, write it yourself and say so.

## Code Quality & Verification
- Follow `AGENTS.md` stack standards. Verify before done: LSP diagnostics (`pyright`/`gopls`) plus targeted tests and linters (`golangci-lint`, `ruff`, `eslint`) on changed files.
- **Response Style**: Direct, action-oriented, no preamble or recap. Show targeted diffs, never full unmodified files.

# Compact instructions
When compacting, keep: the current task and its acceptance check, files changed, commands that verify them, unresolved failures, and rules the user stated. Drop tool output already acted on.
