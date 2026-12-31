# Claude Code Directives

@RTK.md

## Context & Token Discipline
- **Targeted Reads**: Over 200 lines, search first (`rg -n`, `ast-grep -p`, `~/.claude/scripts/code-skeleton <file>`) then read the range with `offset`/`limit`. Read whole only when the task depends on all of it.
- **Script Over Chat**: Large logs/JSON/datasets — run a `python3`/`jq`/`rg` one-liner to extract the answer, never read raw into context.
- **Filter Output**: Pipe builds/tests to failures only (`| rg -A5 -E "FAIL|ERROR"` or `| tail -n 60`).
- **Skeletons**: `repomix --compress --include '<glob>'` for multi-file interfaces; `graphify path`/`explain` where `graphify-out/` exists.
- **Session Hygiene**: `/compact` with a focus prompt, or `/handoff` + `/clear`, when a task ends. Browser testing in its own session; read page text, screenshot only when layout matters.

## Model Routing (Claude-only)
- **This session (Sonnet/Opus) plans AND writes every line of code.** No external worker writes code; no local model. Architecture, multi-file debugging, security/concurrency, migrations, deploys — and the implementation itself.
- **Haiku subagents do the cheap bulk, never design**: broad multi-file scans (`doc-researcher`), test/lint runs (`test-runner`), and scaffolding from an exact spec you wrote (`code-builder`). They return findings and diffs, not decisions.
- **Supervision**: `code-simplifier` refines your own recent code without changing behavior; `/supervise` reviews a diff for bugs, security, and over-engineering.
- **Escalate effort, not models**: a hard task gets more thinking from this session, not a different model.

## Code Quality & Verification
- Follow `AGENTS.md` stack standards. Verify before done: LSP diagnostics (`pyright`/`gopls`) plus targeted tests and linters (`golangci-lint`, `ruff`, `eslint`) on changed files.
- **Response Style**: Direct, action-oriented, no preamble or recap. Show targeted diffs, never full unmodified files.

# Compact instructions
When compacting, keep: the current task and its acceptance check, files changed, commands that verify them, unresolved failures, and rules the user stated. Drop tool output already acted on.
