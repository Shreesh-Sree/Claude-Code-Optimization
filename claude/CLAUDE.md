# Claude Code Directives

@RTK.md

## Context & Token Discipline
- **Targeted Reads**: Never read entire files > 200 lines; use `offset`/`limit`, `rg -n`, `ast-grep -p`, or `~/.claude/scripts/code-skeleton <file>`.
- **Script Over Chat**: For large logs, JSON, or datasets, write/run a one-liner (`python3`, `jq`, `rg`) to extract the answer instead of reading raw files into context.
- **Filter Command Output**: Pipe verbose build/test output to failures only (`| rg -A5 -E "FAIL|ERROR"` or `| tail -n 60`).
- **Delegate Bulk Scans**: Offload broad multi-file exploration (`doc-researcher`) and test runs (`test-runner`) to `haiku` subagents.
- **Qwen-Worker First (Hybrid Execution)**: Shift routine code generation, boilerplate, unit tests, isolated refactors, and first-pass diff reviews to `qwen-worker` MCP (`qwen_generate`, `qwen_write_tests`, `qwen_review_diff`). Reserve the primary Claude model strictly for architecture, hard multi-file debugging, security/concurrency review, and `/supervise` verification.
- **Subsystem Skeletons**: Use `repomix --compress --include '<glob>'` for multi-file interfaces; use `graphify path` / `graphify explain` in repos with `graphify-out/`.
- **Session Hygiene**: Run `/compact` around 50% context with a focus prompt, or `/handoff` + `/clear` when switching tasks.

## Code Quality & Verification
- Follow `AGENTS.md` stack standards (Go 1.26+, Python `uv`/Pydantic v2, TS strict, OWASP, minimal lines, zero AI slop).
- **Verify Before Done**: Check LSP diagnostics (`pyright`/`gopls`) and run targeted unit tests + linters (`golangci-lint`, `ruff`, `eslint`) on changed files.
- **Response Style**: Direct, action-oriented, no preamble or recap summaries. Show targeted diffs/edits, never full unmodified files.

# graphify
- When the user types `/graphify`, follow `~/.claude/skills/graphify/SKILL.md`.
