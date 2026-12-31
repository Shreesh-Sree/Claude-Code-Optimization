# Claude Code Optimization

A production-tested Claude Code configuration stack engineered for **minimal token consumption** and **first-class code quality**.

## Measured Results

Tested on `claude -p "ok" --output-format json`:

| Metric | Before | After | Delta |
| --- | ---: | ---: | ---: |
| Cold-start total input | 59,289 | 26,305 | **-55.6%** |
| Cold-start cache-create (true fresh cost) | — | 17,414 | **-30%** in the second pass |
| Cold-start cost (Sonnet, cached) | $0.1928 | $0.0027 | **-98.6%** |
| Startup tools loaded | 575 | 23 | **-96%** |
| User skill directories | 287 | 3 curated | **-99%** |
| SessionStart hook errors | 1 (`agent-protocols`) | 0 | **Fixed** |
| `~/.claude` on disk | 2.1G | 1.1G | **-48%** |

Every number above is measured, not estimated — see [GUIDES.md §9](GUIDES.md#9-measuring-the-floor-find-your-real-cost) for the cache-busted probe method, the per-component cost table, and the `~/.claude` state-cleanup pass (2.1G → 1.2G).

Ongoing savings (Headroom proxy, lifetime): **6,883 requests proxied, 20.3M tokens saved by compression, $4,323 saved on cache reads** (2.06B cache-read tokens).

## What's Inside

- **[`claude/settings.json`](claude/settings.json)** — Core tuning:
  - `ENABLE_CLAUDEAI_MCP_SERVERS=false`: Stops syncing web `claude.ai` MCP connectors (e.g., Adobe, Cowork SaaS tools) into CLI sessions.
  - `ENABLE_TOOL_SEARCH=true`: Defers MCP tool JSON schemas so they load on demand via `ToolSearch` instead of every turn.
  - `CLAUDE_CODE_SUBAGENT_MODEL=haiku` + `CLAUDE_CODE_SUBAGENT_EFFORT=low`: Routes built-in `Explore` / background subagents to Haiku instead of Sonnet/Opus (~5–10x cheaper subagent searches).
  - `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1`: Disables non-essential telemetry/feature-flag network traffic.
  - `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE=60`: Triggers compaction at 60% context to prevent context rot and runaway per-turn cache costs.
  - `ENABLE_PROMPT_CACHING_1H=1`: Extends the prompt-cache TTL from 5 minutes to an hour on API-key auth, so returning from a break is a cache hit instead of a full re-prefill.
  - `BASH_MAX_OUTPUT_LENGTH=15000`: Command output above the limit spills to a file with only a preview kept in context — stops 400-line test runners from riding along every remaining turn.
  - **Hooks**: `PreToolUse` (rtk output compression + shunt read guards), `PostToolUse` (`post-edit-check`), `Stop` (`stop-check` — the repo's own check must pass before Claude may stop), and `Notification` (`notify` — desktop alert when Claude needs you).
  - `blockWritesOutsideWorkingDirectories`: `Write`/`Edit`/`NotebookEdit` refuse paths outside the working directories in every permission mode (shell commands still need the `Bash` hook).
  - `SHUNT_MIN_LINES=250`: Blocks accidental full-file dumps over 250 lines.
  - **Hooks & Plugins**: `rtk` (`PreToolUse: Bash` output compression), `post-edit-check` (`PostToolUse: Write|Edit` auto-format with `gofmt`/`ruff` and concise lint feedback), `shunt` (file-read guardrails), `ponytail` (YAGNI / stdlib-first / minimal-line discipline), `tokeneconomizer` (learned repo facts + failure-loop guard).
  - **Plugins off by default**: `cloudflare` (2.3k tokens for 6 skills you invoke rarely), all LSP plugins, and every `@synced` cowork plugin. Turn one on when a project actually needs it.
  - **`permissions.deny`**: Hard-blocks `Read` on `node_modules`, `dist`, `build`, `.next`, `coverage`, `__pycache__`, `.venv`, lockfiles (`package-lock.json`, `pnpm-lock.yaml`, `yarn.lock`, `uv.lock`, `go.sum`), and `.env*` files.
  - **`statusLine`**: Live `[PONYTAIL]` badge, active model, color-coded context `%`, and session cost.
- **[`claude/CLAUDE.md`](claude/CLAUDE.md)** — Lean Claude Code directives: targeted reads, script-over-chat for large files/logs, filtered test outputs, subagent delegation, a 3-tier **model routing policy** (frontier for P0/P1 + supervision, local model for everything else, haiku subagents for bulk scans), and compact instructions.
- **[`claude/AGENTS.md`](claude/AGENTS.md)** — Universal engineering & stack standards (Go 1.26+, Python `uv`/Pydantic v2, TypeScript strict, security/OWASP, minimal code). Slimmed to the rules that change behavior.
- **[`claude/AGENTS-PROFILE.md`](claude/AGENTS-PROFILE.md)** — Developer profile and machine details, split out of `AGENTS.md` so the always-loaded file stays lean. Reference only.
- **[`claude/RTK.md`](claude/RTK.md)** — Output-compression guidance for `rtk`.
- **[`claude/.claudeignore`](claude/.claudeignore)** — Context-exclusion list: media, lockfiles, archives, venvs, caches, and profiling blobs never enter context.
- **[`claude/scripts/routing-directive`](claude/scripts/routing-directive)** — One-line model-routing policy injected per turn (Bending Spoons harness pattern). Wire it as a `UserPromptSubmit` hook if you want the policy enforced per prompt instead of living in `CLAUDE.md`.
- **[`claude/scripts/hr-strip-shim.py`](claude/scripts/hr-strip-shim.py)** — Optional local proxy that strips OpenAI-style `reasoning_effort` from Anthropic-bound requests (stopgap for subscription gateways that reject it).
- **[`claude/agents/`](claude/agents/)** — Specialized lightweight subagents (`doc-researcher` & `test-runner` & `code-builder` on Haiku; `code-simplifier` on Opus).
- **[`claude/commands/`](claude/commands/)** — `/handoff` (clean session reset), `/supervise` (frontier review/hardening over worker diffs), and `/clone-website`.
- **[`claude/rules/`](claude/rules/)** — path-scoped rules (`.claude/rules/*.md` with `paths:` frontmatter) that load only when Claude works in the matching directory, so a backend-only convention never taxes a frontend session. Two worked examples plus a README.
- **Plugins enabled by default**: [`ponytail`](https://github.com/DietrichGebert/ponytail) (lazy senior dev mode: `/ponytail`, `/ponytail-review`, `/ponytail-audit`, `/ponytail-debt`, `/ponytail-gain`), [`shunt`](https://github.com/spotify/portal-ai-plugins) (Spotify's large-I/O gate + AiKA delegation), [`tokeneconomizer`](https://github.com/microsoft/TokenEconomizer) (Microsoft's learned repo memory + tool pruning).
- **[`claude/scripts/`](claude/scripts/)** — `code-skeleton` (85–95% token reduction for file APIs), `post-edit-check` (silent `gofmt`/`ruff` quality gate), `stop-check` (`Stop` hook: runs the repo's own check and sends Claude back on failure, silent on success), `notify` (`Notification` hook: desktop alert via `notify-send` → `dbus-send` → terminal bell), `statusline` (live context/cost bar), `routing-directive` (the Claude-only routing policy injector), `hr-strip-shim.py` (optional `reasoning_effort` stripper), and the `shunt` hook scripts.
- **Claude-only model routing — Opus/Sonnet orchestrate, haiku works** — the frontier session plans, decomposes, writes exact specs, and reviews every diff; it never hand-writes implementation. Haiku does all the jobs: `code-builder` writes the code (features, boilerplate, tests, docstrings, refactors), `doc-researcher` runs bulk scans, `test-runner` runs checks. No external worker, no local model in the loop.

## Quick Start

### Linux / macOS

```bash
git clone https://github.com/Shreesh-Sree/Claude-Code-Optimization.git
cd Claude-Code-Optimization
chmod +x install.sh
./install.sh
```

### Windows

Claude Code runs natively on Windows 10 1809+ — no WSL required. From **PowerShell**:

```powershell
winget install Anthropic.ClaudeCode   # Claude Code
winget install Git.Git                # Git Bash - the Bash tool and every hook need it
winget install OpenJS.NodeJS.LTS      # ponytail hooks are `node -e`; ccusage needs node
winget install jqlang.jq              # every hook parses JSON with jq
winget install BurntSushi.ripgrep.MSVC
winget install rtk-ai.rtk             # token-saving output proxy (native hook since v0.37.2)
npm install -g ccusage                # cost receipts from local session logs
```

Then from **Git Bash**:

```bash
git clone https://github.com/Shreesh-Sree/Claude-Code-Optimization.git
cd Claude-Code-Optimization
sh install.sh
```

Quality gates (`gofmt`, `ruff`, `eslint`, `golangci-lint`, `pnpm`) degrade silently when missing — install what your projects use. Two Windows-specific facts: **sandboxing is not supported natively** (use WSL 2 for sandbox-dependent projects), and if Claude Code cannot find Git Bash, set `CLAUDE_CODE_GIT_BASH_PATH` in `settings.json`. The full five-step install list, plugin notes, and gotchas are in [GUIDES.md §12](GUIDES.md#12-windows-support--the-full-install-list).

The installer automatically backs up your existing `~/.claude` files to `~/.claude/backups/` before copying anything.

## Community Tools

Paired with [ccusage](https://github.com/ccusage/ccusage) for cost receipts from your local session logs (`ccusage daily`, `ccusage session --decode`). On the author's machine it reports **4.39B tokens, $1,026 lifetime, 97.9% cache hit rate** — the number that justifies the whole optimization effort. See [GUIDES.md §11](GUIDES.md#11-community-tools-worth-installing) for the full verdict table on what is worth installing and what this setup already covers.

## Guides

See **[GUIDES.md](GUIDES.md)** for the full breakdown of:
- Why tokens blow up in Claude Code (and how to measure yours)
- Plugin, MCP, and Skills hygiene
- Daily workflow (`/clear`, `/compact`, `/handoff`, subagents, script-over-chat)
- Model routing (Opus/Sonnet orchestrate, haiku writes) and the Stop/Notification hooks
- Measuring the floor, community tools, and the complete Windows install list
- Code quality enforcement (LSPs, `ponytail`, `shunt`, `rtk`, `ast-grep`)
