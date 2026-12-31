# Claude Code Optimization Guide

A practical playbook for cutting Claude Code token usage by 40–70% while improving code quality and eliminating context rot.

---

## 1. Measure Your Baseline First

Before changing anything, measure your cold-start token footprint:

```bash
claude -p "ok" --output-format json --dangerously-skip-permissions | python3 -c '
import sys, json
d = json.load(sys.stdin)
u = d.get("usage", {})
total = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
print("total_input_tokens:", total, "cost_usd:", d.get("total_cost_usd"))
'
```

Inside an interactive session, run `/context` and `/mcp` to see exactly what is eating your context window.

---

## 2. Eliminate Hidden Startup Token Taxes

### A. Disable Web `claude.ai` MCP Sync
If you use claude.ai web connectors (Adobe, Slack, Notion, etc.), Claude Code syncs them into CLI sessions by default—injecting hundreds of tool schemas into every turn.
```json
"env": {
  "ENABLE_CLAUDEAI_MCP_SERVERS": "false"
}
```

### B. Force Lazy MCP Tool Loading
Even local MCPs (Playwright, Firecrawl, AWS, etc.) inject full JSON schemas upfront unless deferred. Setting `ENABLE_TOOL_SEARCH` to `"true"` loads schemas on demand via `ToolSearch`:
```json
"env": {
  "ENABLE_TOOL_SEARCH": "true"
}
```
*(Tip: keep only 1 browser MCP active at a time in `~/.claude.json` instead of 3–4 overlapping ones.)*

### C. Disable Unused `@synced` Cowork Plugins
If you have Cowork/claude.ai plugins synced into `~/.claude/plugins/synced/` (such as `bio-research`, `sales`, `finance`, `legal`, `marketing`, `carta-cap-table`, `wix`, `canva`, etc.), disable them:
```bash
claude plugin disable <plugin-name>@synced
```

### D. Keep `~/.claude/skills/` Lean
Unlike MCP tools, skill descriptions are listed in the system prompt even when `ENABLE_TOOL_SEARCH=true`. Having 200+ unused skills in `~/.claude/skills/` costs ~10k+ tokens on every session start. Periodically remove skill packs you don't actively use.

---

## 3. Keep `CLAUDE.md` & `AGENTS.md` Deduplicated

- **`CLAUDE.md` is loaded on every turn.** Keep it under ~50 lines—only Claude Code-specific workflow rules, build/test commands, and non-obvious repo gotchas.
- **Avoid repeating `AGENTS.md` inside `CLAUDE.md`.** Claude Code's built-in `cc-plugin-agents-md` already loads `AGENTS.md`.
- **Enforce hard rules with Hooks, not prose.** Use `shunt` / `PreToolUse` hooks for zero-exception rules instead of long paragraphs begging the model not to read huge files.

---

## 4. The Token-Saving Tool Stack

| Tool / Plugin | Role | Why It Matters |
| --- | --- | --- |
| **RTK** (`rtk hook claude`) | Compresses Bash output | Strips noisy `git`, `ls`, and test-runner boilerplate before it enters context. |
| **Post-Edit Gate** (`post-edit-check`) | `PostToolUse` (`Write\|Edit`) | Auto-formats Go/Python (`gofmt`/`ruff`) and emits concise lint errors only when broken (0 tokens on clean edits). |
| **`permissions.deny`** | Hard `Read` blocklist | Blocks accidental 50k-token reads of `node_modules`, `dist`, `uv.lock`, `package-lock.json`, `go.sum`, and `.env*`. |
| **`statusLine`** | Live context bar | Surfaces `[PONYTAIL]`, model, context `%` (green/amber/red), and session cost so you know when to `/compact` or `/clear`. |
| **Shunt** (`SHUNT_MIN_LINES=250`) | Blocks large file dumps | Forces targeted `offset`/`limit` reads or `rg`/`ast-grep` instead of 1,000-line `Read`s. |
| **Ponytail** | YAGNI & minimal code | Prevents over-engineering, boilerplate wrappers, and verbose explanations. |
| **TokenEconomizer** | Repo memory + loop guard | Remembers repo facts across sessions and stops failing retry loops early. |
| **`code-skeleton`** | Signature extractor | Extracts types, interfaces, and function headers with 85–95% fewer tokens. |
| **`ast-grep`** | Structural code search | Finds exact AST patterns across Go/TS/Python without regex false positives. |
| **`repomix --compress`** | Subsystem skeletons | Packs multi-file interfaces without implementation bodies. |

---

## 5. First-Class Code Quality

1. **Enable Language Servers (`gopls-lsp`, `pyright-lsp`)**: Gives Claude Code instant compiler/type diagnostics after edits without burning turns on full builds.
2. **Use Haiku Subagents for Bulk Work**:
   - `doc-researcher` (`model: haiku`): Reads 10+ files or docs in an isolated context and returns only structured bullets.
   - `test-runner` (`model: haiku`): Runs tests and returns only failing assertions/diffs.
   - `code-builder` (`model: haiku`): Scaffolds boilerplate from exact specs.
3. **Use `code-simplifier` (`model: claude-opus-4-6`)** after complex changes to refine clarity without changing behavior.
4. **Enforce Verification**: Always run targeted unit tests and linters (`golangci-lint`, `ruff`, `eslint`) before finishing.

---

## 6. Daily Session Hygiene

- **`/clear` between unrelated tasks**: Never run one marathon session across multiple features.
- **Compact early (`CLAUDE_AUTOCOMPACT_PCT_OVERRIDE=60`)**: Or manually run `/compact focus on <current task>` around 50% context.
- **`/handoff` before resetting**: Summarizes goal, modified files, decisions, and next steps so you can `/clear` cleanly at 0 context cost.
- **Script over Chat**: For large logs, CSVs, or JSON files, ask Claude to run a `python3`/`jq`/`rg` one-liner rather than reading the raw file into chat.

---

## 7. Tiered Model Routing & Open-Weight Hybrid (Bending Spoons Pattern)

Cutting AI coding spend by 90% while shipping more PRs comes from **routing each task to the cheapest model that can solve it**, and using **frontier models to plan and supervise**:

1. **Tier 1 — Self-Hosted Open-Weight ($0 Claude quota)**:
   Use [`qwen-worker`](qwen-worker/) (MCP tools `qwen_generate`, `qwen_write_tests`, `qwen_review_diff` inside Claude Code, or the `qwen-worker` CLI) against your Unsloth/vLLM server for code generation, unit tests, boilerplate, and first-pass diff reviews—or [`claude-local`](claude/scripts/claude-local) for standalone Ollama sessions.
2. **Tier 2 — Fast Cloud Subagents (`haiku`)**:
   `CLAUDE_CODE_SUBAGENT_MODEL=haiku` + `doc-researcher` / `code-builder` / `test-runner` handle 80% of file exploration, boilerplate scaffolding, and test execution at a fraction of Sonnet/Opus cost.
3. **Tier 3 — Frontier Supervisor (Sonnet / Opus + `/supervise`)**:
   Switch to your frontier session and run `/supervise` to review `git diff`, catch security/concurrency bugs, simplify with `code-simplifier`, and verify with `test-runner`.

The routing policy ships as a one-line `UserPromptSubmit`-style injection ([`claude/scripts/routing-directive`](claude/scripts/routing-directive)) so the model never forgets which tier it is in. Escalation rule: two Tier-1 failures, work spanning >3 files, or any security/concurrency involvement goes back to the frontier model.

---

## 8. Proxy-Level Savings (Headroom)

Config pruning cuts what enters context; a **proxy** cuts what the API bills you for. Running Claude Code through [Headroom](https://headroomlabs.ai) (Docker compose stack: `headroom proxy` → optional `reasoning_effort`-stripping shim → Anthropic) adds:

- **Prompt compression** before the request is billed (per-request before/after tokens logged to `savings_events.jsonl`).
- **Cache optimization**: lifetime numbers on the author's machine — 2.06B cache-read tokens, **$4,323 saved** vs. re-pricing input at list rate.
- **Subscription utilization tracking** (5-hour / 7-day windows) so you know when to shift load to the local tier.

The stopgap shim ([`claude/scripts/hr-strip-shim.py`](claude/scripts/hr-strip-shim.py)) strips OpenAI-style `reasoning_effort` that some Anthropic subscription gateways reject with 400s. Delete it once your Claude Code version stops sending the key.

---

## 9. Windows Support

Everything in this stack runs on Windows 11 through **Git Bash** (bundled with Git for Windows); no WSL required.

| Component | Windows status |
| --- | --- |
| `settings.json`, `CLAUDE.md`, `AGENTS.md`, skills, plugins | Identical — `~/.claude` = `%USERPROFILE%\.claude` |
| Hooks (`post-edit-check`, `shunt-check-*`, `rtk`) | Run under Git Bash; need `jq` (`scoop install jq`) |
| `statusline` | Bash script runs via Git Bash; Ponytail also ships a native PowerShell variant |
| `qwen-worker` (CLI + MCP) | Pure Python stdlib — runs anywhere Python 3.12+ does |
| `hr-strip-shim.py` | Pure stdlib Python — runs anywhere |
| Headroom Docker stack | Docker Desktop; same compose file |
| Ponytail config | `%APPDATA%\ponytail\config.json` instead of `~/.config/ponytail/` |

Install on Windows:

```powershell
scoop install jq ripgrep   # or: winget install jqlang.jq BurntSushi.ripgrep.MSVC
git clone https://github.com/Shreesh-Sree/Claude-Code-Optimization.git
cd Claude-Code-Optimization
sh install.sh
```

Gotchas:
- Always run `install.sh` from **Git Bash**, not CMD/PowerShell directly.
- `gofmt`/`ruff`/`eslint` must be on PATH for `post-edit-check` to do anything; it degrades silently (emits `{}`) when they are missing.
- Line endings: keep `*.sh` and the `claude/scripts/*` files LF (`git config core.autocrlf input` recommended).
- Paths with spaces work, but prefer project dirs without them for the job-queue/worktree tooling.
