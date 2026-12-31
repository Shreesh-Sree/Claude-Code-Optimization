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

## 7. Model Routing — Opus/Sonnet Orchestrate, Haiku Works

One frontier session plans; a haiku workforce executes. The frontier model never hand-writes implementation — it briefs, reviews, and decides.

1. **Tier 1 — This session (Opus/Sonnet) orchestrates.** Plans, decomposes the task, writes the exact specs, reads every diff, runs the checks, and decides. Implementation is *not* its job.
2. **Tier 2 — Haiku does all the jobs.** `CLAUDE_CODE_SUBAGENT_MODEL=haiku` + `CLAUDE_CODE_SUBAGENT_EFFORT=low`:
   - `code-builder` — **the workhorse writer**: implements the orchestrator's specs. Features, boilerplate, tests, docstrings, refactors, config. Full working code, no stubs; reports back only when a spec is genuinely ambiguous.
   - `doc-researcher` — bulk multi-file scans and doc research. Returns findings and line numbers, *not recommendations* (Tier 1 decides).
   - `test-runner` — runs targeted tests/linters, returns only failing assertions and diffs.
   - Standalone: `claude -p "<files, change, acceptance check>" --permission-mode acceptEdits` on a haiku model. It cannot run commands, so Tier 1 runs the tests.
3. **Tier 3 — Refine and review.** `code-simplifier` (also haiku — refining is writing work) sharpens recently modified code without changing behavior; `/supervise` reviews a diff for bugs, security holes, and over-engineering. **All four agents run on haiku**; the frontier session only reads their output and decides.

The policy ships as a one-line injection ([`claude/scripts/routing-directive`](claude/scripts/routing-directive)) so the orchestrator never forgets its role.

**Why haiku can be trusted with the writing:** the spec carries the judgment. When Tier 1 writes "change X in file Y, acceptance check Z, match the pattern in W", the remaining work is mechanical — and haiku at low effort does mechanical work for ~5–10x less. The orchestrator's tokens go into the part that actually needs intelligence: decomposition and review.

**The escape hatch:** if haiku fails a task twice, Tier 1 writes it itself and says so. Orchestration is a default, not a cage.

> History: this repo first routed Tier 1 to a self-hosted `qwen-worker` (MCP + CLI against an Unsloth/vLLM endpoint), then to "Claude writes everything". Both lost. The worker fleet lost on handoff cost; the write-everything mode lost on price. **Orchestrator + haiku workforce** is the configuration that survived.

## 8. Proxy-Level Savings (Headroom)

Config pruning cuts what enters context; a **proxy** cuts what the API bills you for. Running Claude Code through [Headroom](https://headroomlabs.ai) (Docker compose stack: `headroom proxy` → optional `reasoning_effort`-stripping shim → Anthropic) adds:

- **Prompt compression** before the request is billed (per-request before/after tokens logged to `savings_events.jsonl`).
- **Cache optimization**: lifetime numbers on the author's machine — 2.06B cache-read tokens, **$4,323 saved** vs. re-pricing input at list rate.
- **Subscription utilization tracking** (5-hour / 7-day windows) so you know when to shift load to the local tier.

The stopgap shim ([`claude/scripts/hr-strip-shim.py`](claude/scripts/hr-strip-shim.py)) strips OpenAI-style `reasoning_effort` that some Anthropic subscription gateways reject with 400s. Delete it once your Claude Code version stops sending the key.

---

## 9. Measuring the Floor (Find Your Real Cost)

Most token advice is folklore. Measure it. The method:

1. **Bust the cache every run.** A repeated prompt is served from `cache_read`, so `total_input` looks flat and tells you nothing. Send a random prompt each time and read `cache_creation_input_tokens` — that is the true fresh-start cost.
2. **Move one component out, re-measure.** Rename `~/.claude/skills`, or one `.md` file, or flip one `enabledPlugins` entry to `false`, run the probe, move it back. The delta is that component's marginal cost per turn.
3. **Compare against the bare floor.** With no `CLAUDE.md`/`AGENTS.md`/skills, whatever remains is the system prompt + built-in tools + enabled plugins + MCP schemas. That is your irreducible minimum; everything above it is a choice.

```bash
probe() {
  claude -p "ok-$RANDOM$RANDOM" --output-format json 
  | python3 -c 'import sys,json;u=json.load(sys.stdin)["usage"];print(u["input_tokens"]+u["cache_creation_input_tokens"]+u["cache_read_input_tokens"], "create=", u["cache_creation_input_tokens"])'
}
```

Measured on this setup (tokens/turn, cache-busted):

| Component | Marginal cost | Decision |
| --- | ---: | --- |
| Bare floor (system prompt + built-ins + plugins + MCP) | 27,743 | irreducible |
| `AGENTS.md` at 6.3KB | 2,619 | **slimmed to 5KB** (profile → `AGENTS-PROFILE.md`) |
| `CLAUDE.md` at 2.7KB | 1,280 | **slimmed to 2.1KB** |
| `cloudflare` plugin (6 skills) | 2,294 | **disabled** |
| `ponytail` plugin | 2,666 | kept (the persona is the point) |
| caveman loose files (`registry.json`, `.mjs`, `synced/`) | 4,248 | **archived** |
| 33 `aws-*`/`golang-*` skills + 12 workflow skills | ~4,500 | **archived** (287 → 3 skills) |
| `duckduckgo` MCP | ~70 | removed (built-in `WebSearch` covers it) |
| `headroom` MCP | ~70 | removed (proxy already in-path via `ANTHROPIC_BASE_URL`) |
| `firecrawl`/`playwright`/`chrome-devtools` MCP | ~200 | removed (3 overlapping browser MCPs → 0; add one back per project when needed) |
| `shunt` plugin | 132 | kept (cheap, hard gate) |
| `tokeneconomizer` plugin | 324 | kept (learns per repo) |
| `cc-local` MCP (5 tools) | ~70 | kept (the job queue) |

**Result: 36,277 → 28,839 total input (−20.5%), cache-create 24,864 → 17,414 (−30%), and −51% vs. the original 59,289 baseline.** Tools loaded: 23.

A follow-up pass found 30 more tokens to cut: `enabledPlugins` entries pointing at plugins whose directories had been deleted (the `@synced` cowork set, `ui-ux-pro-max`) were still being resolved at startup. Removing the dangling entries took cold start to **26,305 (−55.6% vs. baseline)**. Lesson: **prune the plugin list when you delete a plugin directory** — a disabled-but-listed plugin is not free.

### Make the learner actually learn (systemd timers)

TokenEconomizer only learns from sessions it has *folded*, and folding is a manual `te fold`. Wire it up and it compounds:

```ini
# ~/.config/systemd/user/te-fold.service  (hourly)
[Service]
Type=oneshot
Environment="HOME=/home/shreesh"
ExecStart=/bin/bash -c 'for d in <repo1> <repo2> ...; do [ -d "$d" ] && te --cwd "$d" fold || true; done'
```

```ini
# ~/.config/systemd/user/te-fold.timer
[Timer]
OnBootSec=15min
OnUnitActiveSec=1h
Persistent=true
```

Plus a weekly `te toolprune apply` unit. Three things that bit:

1. **`HOME` must be set explicitly** in the unit. Otherwise `te` resolves state under a different root and reports `0 folded` while the real state sits elsewhere.
2. **Split state happens when a repo moves.** `AetherCode_Desktop_App` had 37 sessions under one key and 0 under the new one because the checkout path changed. `te repos merge OLDKEY NEWKEY` reunified them — 33 folded sessions, 7.6M effective tokens, recovered.
3. **`te toolprune refresh-catalog`** records the full tool catalog; without it, only *observed* tools count as evidence and the proposal stays empty.

Then turn the mechanisms on per repo: `te config set microskills=on` (facts learned from finished sessions; `envfacts` learns without model calls, `envfacts+distiller` also proposes every 3 sessions).

Measured after wiring: AetherCode 2 folded / 9.9M effective tokens; Desktop App 33 folded / 7.6M; home dir 96 folded / **213.7M effective tokens** at 1.9% plugin overhead. The overhead number is the one to watch — it is TE's own token tax, and it should stay near 2%.

### Keep `~/.claude` itself clean

State accumulates fast and slows `--resume` and plugin scans without costing a single token:

| What | Found | Action |
| --- | ---: | --- |
| Marketplaces installed but never enabled (`brag`) | 113M | remove from `known_marketplaces.json` + `installed_plugins.json` |
| Plugin caches for disabled plugins (`vercel` 173M, `ui-ux-pro-max` 58M) | 231M | delete; re-downloads when enabled |
| `plugins/synced/` (all `@synced` plugins disabled) | 73M | delete, plus the dangling `enabledPlugins` entries |
| Temp project session dirs (subagent judges, eval sandboxes) | 126 dirs | archive |
| Big session `.jsonl` logs (>5M, archived) | 902M | gzip → 429M |
| Dead project entries in `.claude.json` | 18 | prune |

`~/.claude`: **2.1G → 1.1G**. Gzipping archived session logs is safe — only recent sessions are read plain.

### Compacting session logs (the 62% problem)

Profiling a 506MB session log showed where the bytes actually are:

| Line type | Share | Keep? |
| --- | ---: | --- |
| `user` (tool results echoed back) | 62% | yes — the conversation |
| `api-request-blob` / `-shape` / `-route` | 15% | **no** — request bookkeeping, replayed every turn |
| `assistant` | 11% | yes |
| `attachment` | 7.5% | yes |
| `call-started`, `ai-title`, `last-prompt`, `queue-operation` | 4% | **no** |

Stripping the bookkeeping types cut one log 260MB → 214MB and another 114MB → 90MB with zero loss of conversation. The reason sessions grow so fast: **tool results are re-sent on every turn**, so a long session's log is quadratic in its own length. That is the same fact that makes `cache_read` dominate your bill — and the reason `/clear` beats `/compact` for a genuinely finished task.

### Audit plugins for *dead dependencies*, not just token cost

`shunt` cost only 134 tokens/turn, but its two skills (`bulk-reader`, `code-writer`) delegate to a **Portal CLI that was not installed** — they could never fire. Turning the plugin off and wiring the equivalent hooks directly (`shunt-check-file-size` on `PreToolUse:Read`, `shunt-check-bash-read` on `PreToolUse:Bash`) kept the behavior and dropped the dependency. Same logic for `tokeneconomizer`: 324 tokens/turn for a plugin with **zero folded sessions and zero learned facts** — it had not earned its keep yet.

Rule: for each enabled plugin ask *what does it need to work?* If that dependency is absent, or its measured output is still zero, disable it and inline what you actually use.

Two lessons that generalize:

- **Plugins and loose files in `~/.claude/skills/` cost more than the skills themselves.** A `registry.json` + engine `.mjs` bundle charged 4.2k tokens while the actual skill bodies were nearly free. Audit what sits in the skills directory, not just the skill count.
- **Cold start is not where the money is.** The Headroom ledger shows $4,323 saved on 2.06B cache-read tokens against $352 of total input cost. A smaller *stable* prefix mainly buys cheaper cache-writes and slower context rot — worth doing, but do not expect it to halve your bill.

---

## 10. What the Docs Say (and What Changes Your Bill)

Cross-checked against Anthropic's own guidance — [Best practices](https://code.claude.com/docs/en/best-practices), [How Claude Code uses prompt caching](https://code.claude.com/docs/en/prompt-caching), [Maximizing the value of your Claude Code sessions](https://claude.com/resources/articles/maximizing-the-value-of-your-claude-code-sessions), and [model & effort selection](https://claude.com/resources/articles/claude-model-and-effort-level-in-claude-code).

### The cache is prefix-matched, so *order* is everything

Requests always go out as **tool definitions → system prompt → conversation** (with `CLAUDE.md` at the front of the conversation). The match is exact from the start forward, so anything that changes *further towards the front* re-prefills everything behind it. Appending a tool result to the end is the ideal case — nothing is behind it.

Cache-busting actions, and when to take them:

| Action | Cost | Cheap moment |
| --- | --- | --- |
| `/model` | every model has its own cache — full re-prefill | session start, or right after `/clear` |
| `/effort` | part of the cache key — full re-prefill | same |
| Fast mode | separate cache; re-prefill at fast-mode prices | turn it **on** at the start (off is free) |
| `/compact` | rewrites the conversation; system prompt survives | before a break, while the old context is still cached |
| MCP server / plugin change | invalidates unless tool search defers the tools | session start |
| Time | 5 min on an API key, 1 h on a subscription | `ENABLE_PROMPT_CACHING_1H=1` makes it an hour |

**`/rewind` beats `/compact`** when the last few turns went somewhere unwanted. Rewinding only cuts those turns off the end, so everything before them is still cached and it costs nothing. Compacting rewrites the whole conversation, so it always costs something.

### Two env vars worth setting

```json
"env": {
  "ENABLE_PROMPT_CACHING_1H": "1",
  "BASH_MAX_OUTPUT_LENGTH": "15000"
}
```

- `ENABLE_PROMPT_CACHING_1H=1` — extends the cache TTL from 5 minutes to an hour on API-key auth. If you step away from the keyboard and come back, the next turn is a cache hit instead of a full re-prefill.
- `BASH_MAX_OUTPUT_LENGTH` — output above the limit is written to a file with only a short preview kept in the conversation. The default (30k) is generous; a test runner printing 400 passing lines fits under it and those 400 lines then ride along on *every* remaining turn. Lowering it to 15k spills more of that noise to disk.

### Scope rules to paths instead of growing `CLAUDE.md`

A rule that only matters in one part of the codebase should not tax every session. `.claude/rules/<name>.md` with a `paths:` frontmatter loads only when Claude works there:

```markdown
---
paths:
  - "backend/**/*.go"
---
- Structured error wrapping; never discard, verify with `errors.Is`/`errors.As`.
- `ctx context.Context` is the explicit first parameter on every I/O call.
- One service at a time: `make test-svc <name>`, not the whole suite.
```

Same idea for procedures: a release runbook belongs in a **skill** (name + description load every session, the body loads only when used), and a workflow with side effects gets `disable-model-invocation: true` so only you can start it.

### Deterministic vs non-deterministic instructions

The single most useful framing from the docs:

|  | Claude decides | You configure |
| --- | --- | --- |
| What to do | prompt, `CLAUDE.md`, skills | hooks, user-invocable-only skills |
| What it can touch | auto mode's classifier | deny rules, sandbox, managed settings |
| When it's done | a request for evidence, `/goal` | tests, typecheck, a `Stop` hook, CI |
| How much it spends | effort level | `--max-turns`, `--max-budget-usd` |

**If you keep adding emphasis to a `CLAUDE.md` line and Claude still misses it, the line belongs in a hook.** The reverse holds too: if a hook enforces something that is only a preference, delete it and let Claude decide. This setup already lives by that rule — `shunt-check-*`, `post-edit-check`, and `rtk` are hooks, while style guidance stays in `CLAUDE.md`.

### Effort is not "thinking time"

Effort controls how many files Claude reads, how much it verifies, and how far it pushes before checking in. At high effort the same prompt generates roughly **7x more tokens**. The diagnostic:

- Claude had the context, clearly tried, and still got it wrong → **pick a larger model.**
- Claude got it wrong by skipping a file, not running tests, or bailing midway → **raise effort.**
- You're raising effort on a task that shouldn't need it → the fix is upstream, in your context or how the task is scoped.

For grunt work there is a step below `/effort low`: `MAX_THINKING_TOKENS=0 claude` turns thinking off for that session.

### Prompt-level habits that pay

- **@-mention files** instead of naming paths — the file attaches to your message, so there is no Read call at all. Mention it once per conversation; re-mentioning attaches a second copy.
- **Put your daily noisy commands in `CLAUDE.md` with quiet flags** (`--reporter=dot`, `| tail -n 60`). A few lines that save hundreds of lines per session.
- **`be ambitious`** is the one phrase that still helps: Claude reads requests conservatively and builds the smallest thing that satisfies them, because it cannot see how much you were hoping for. Say the scope.
- **Interview before prompting** when you do not know what you want: *"Interview me until you could write the spec, then write it to SPEC.md."* Then start a fresh session to build from it — clean context, written definition of done.
- **`/doctor prompt-audit`** flags instructions written for older models, files that no longer exist, and contradictions across `CLAUDE.md`, `AGENTS.md`, and skills. Run it after any big config change.

---

### The `Stop` hook: give Claude a check it cannot skip

> *"Claude stops when the work looks done. If it has nothing to run that tells it whether the work actually **is** done, 'looks done' is all it has to go on."*

A `Stop` hook closes that loop deterministically — the harness runs your check and sends Claude back on failure, no matter what the model concluded:

```json
"hooks": { "Stop": [ { "hooks": [ { "type": "command",
  "command": "bash ~/.claude/scripts/stop-check", "timeout": 60 } ] } ] }
```

The script's job is to be **silent on success** — `{}` costs zero tokens, so a clean stop is free. It picks the repo's own check (`make lint`, `pnpm tsc --noEmit`, `ruff check`), tails the output, and only blocks when the output actually names a problem. Two guards that matter:

- **A missing optional tool is not a failure.** `ERR_PNPM` / `command not found` must exit silently, or every project without `tsc` installed gets blocked forever.
- **No project file, no check.** Bail out immediately when there is no `Makefile`, `package.json`, or `pyproject.toml`.

This is the deterministic half of *"give Claude a check to run"* — the other half is `/goal "<condition>"`, where a separate model checks the condition after every turn and Claude keeps going until it is met. Use `/goal` for multi-step work you want to walk away from; use the `Stop` hook for the one check that must always pass.

### Auto memory: keep `MEMORY.md` under 200 lines

Auto memory writes an index (`MEMORY.md`, one line per topic) plus one file per topic, loaded up to **200 lines / 25KB**. Claude Code warns at startup when it exceeds that, and silently truncates beyond it.

The trap is not size — it is **staleness**. A memory index that still says *"cc-local writes all code; model OFF"* after you removed the worker will steer every session wrong. Audit the index after any routing or tooling change; the fix is one line per stale entry, not a rewrite.

### Model and effort on 5.6

Opus 5.6 and Sonnet 5.6 ship with **1M context** ($4/$20 and $2/$10 per Mtok). Two things changed with them:

- **Effort now starts at `medium`** on 5.6, and a level or auto-compact window saved for 5.5 **does not carry over**. Set it again with `/effort` or `/autocompact`.
- Keep `modelSettings` entries for *every* model family you use, including haiku — the workforce should stay at `low` explicitly:

```json
"modelSettings": {
  "claude-haiku-5-5": { "effortLevel": "low" },
  "claude-haiku-5-6": { "effortLevel": "low" },
  "claude-sonnet-5-6": { "effortLevel": "medium" },
  "claude-opus-5-6": { "effortLevel": "medium" }
}
```

Remember the cache rule: **each model and each effort level has its own cache.** Pick both at the start of a session.

---

## 11. Community Tools Worth Installing

The ecosystem has consolidated around a few tools that earn their place. From the community indexes ([awesome-claude-code](https://github.com/hesreallyhim/awesome-claude-code), [awesome-claude-code-subagents](https://github.com/VoltAgent/awesome-claude-code-subagents)) and the 2026 roundups, these are the ones that survived scrutiny:

| Tool | What it does | Verdict here |
| --- | --- | --- |
| **[ccusage](https://github.com/ccusage/ccusage)** | Reads local session logs; reports tokens and cost by day, week, month, session, and 5-hour billing window | **Installed.** The only tool that answers *"what did this actually cost?"* from data, not vibes |
| **[Context7](https://github.com/upstash/context7)** | Live, version-correct docs on demand | Already referenced in `AGENTS.md` as the version-check tool |
| **[ccstatusline](https://github.com/sirmalloc/ccstatusline)** | Customizable status line | Redundant — `scripts/statusline` already shows badge, model, context %, and cost |
| **[Superpowers](https://github.com/obra/superpowers)** | Skills framework: planning, TDD, debugging pipelines | Overlaps `ponytail` + the haiku agents; two orchestration frameworks fight over conventions |
| **[ruflo](https://github.com/ruvnet/ruflo) / BMAD** | Multi-agent orchestration swarms | Overkill — `cc-local` already queues jobs on the server |
| **[serena](https://github.com/oraios/serena)** | Semantic code retrieval via a language server | Worth a look on monorepos; `graphify` covers codebase comprehension here |

### ccusage: the receipts

```bash
npm install -g ccusage        # or: npx ccusage
ccusage daily                 # tokens + cost by day
ccusage session --decode      # per-session breakdown
ccusage weekly                # 5-hour billing windows
```

It reads `~/.claude/projects/**/*.jsonl` — the same logs the rest of this setup manages — so it needs no configuration. Aliases worth having:

```bash
alias ccu='ccusage'
alias ccud='ccusage daily'
alias ccus='ccusage session --decode'
alias ccuw='ccusage weekly'
```

On this machine it reported **4.39B total tokens, $1,026 lifetime, and a 97.9% cache hit rate** — which is the number that justifies the whole optimization effort. When cache reads are 98% of input, every token you keep *out* of the prefix is worth 10x what it looks like.

### The Notification hook (NixOS has no `notify-send`)

```json
"hooks": { "Notification": [ { "hooks": [ { "type": "command",
  "command": "bash ~/.claude/scripts/notify", "timeout": 10 } ] } ] }
```

The script tries `notify-send`, falls back to `dbus-send` against `org.freedesktop.Notifications`, and finally to a terminal bell (`\a`). Without it you find out Claude finished ten minutes after it finished.

### `blockWritesOutsideWorkingDirectories` — a setting, not a hook

```json
"permissions": { "blockWritesOutsideWorkingDirectories": true }
```

Makes `Write`, `Edit`, and `NotebookEdit` refuse paths outside your working directories in every permission mode. It does not cover shell commands, so keep the `Bash` hook for those.

### The rule the community agrees on

> *"More tools is not better. Every MCP server you connect adds its tools to the list Claude has to choose from on each turn, and past a point that longer menu actively degrades tool-selection accuracy."*

Start with three or four. Add more only when a real workflow demands it. This setup ended at **one MCP server** (`cc-local`) and **one plugin** (ponytail) after measuring — which is the opposite of the default install, and the reason it works.

One caveat the roundups skip: **an MCP server is a privileged extension.** It runs with your permissions and can read files, execute commands, and reach the network. Anthropic's own Git MCP server shipped three CVEs (a path-validation bypass, an unrestricted init, and an argument injection) that chained into RCE through a prompt injection. Vet before you connect.

---

## 12. Windows Support — The Full Install List

Claude Code runs natively on **Windows 10 1809+ / Server 2019+** — no WSL required. Two facts from the setup docs drive everything below:

1. **Git for Windows is what makes the Bash tool work.** Without it, Claude Code falls back to the PowerShell tool. Every hook and script in this stack is bash, so Git for Windows is not optional in practice.
2. **Sandboxing is not supported on native Windows.** If you rely on the sandbox (or on `rm-guard`-style guards that assume it), use WSL 2 for those projects; everything else runs fine natively.

### Step 0 — the platform

```powershell
winget install Anthropic.ClaudeCode     # or: irm https://claude.ai/install.ps1 | iex
winget install Git.Git                  # Git Bash - the Bash tool + hooks need it
winget install OpenJS.NodeJS.LTS        # ponytail hooks run `node -e`, ccusage needs node
```

If Claude Code cannot find Git Bash, point it explicitly:

```json
{ "env": { "CLAUDE_CODE_GIT_BASH_PATH": "C:\Program Files\Git\bin\bash.exe" } }
```

WinGet installs do not auto-update — `winget upgrade Anthropic.ClaudeCode` periodically, or use the native installer (`irm https://claude.ai/install.ps1 | iex`), which updates in the background.

### Step 1 — the hard requirements (hooks + statusline die without these)

| Tool | Install | Why |
| --- | --- | --- |
| `jq` | `scoop install jq` or `winget install jqlang.jq` | Every hook parses JSON with it; the statusline too |
| `ripgrep` | `winget install BurntSushi.ripgrep.MSVC` | Targeted reads (`rg -n`), rtk filters, shunt guards |
| `node` | `winget install OpenJS.NodeJS.LTS` | **Ponytail's hooks are `node -e` one-liners** — without node every hook call prints `node: command not found`; ccusage too |

### Step 2 — the token stack (one command each)

| Tool | Install | Notes |
| --- | --- | --- |
| `rtk` | `winget install rtk-ai.rtk` | **Since v0.37.2 the hook is a native binary — no bash/jq needed on Windows.** Then `rtk init -g --agent claude` to register the hook. Needs `rg` on PATH or filters warn. Beware the name collision: `cargo install rtk` may install *Rust Type Kit* instead — verify with `rtk gain` |
| `ccusage` | `npm install -g ccusage` | Cost receipts from `~/.claude/projects/**/*.jsonl`; aliases `ccu`/`ccud`/`ccus`/`ccuw` |
| `ast-grep` | `npm i -g @ast-grep/cli` | Structural code search referenced by `CLAUDE.md` |

### Step 3 — the quality gates (degrade silently, but install them)

| Tool | Install | Used by |
| --- | --- | --- |
| `gofmt` (Go toolchain) | `winget install GoLang.Go` | `post-edit-check` formats `.go` |
| `ruff` | `pipx install ruff` or `winget install astral-sh.ruff` | `post-edit-check` formats/lints `.py`; `stop-check` runs it |
| `eslint` + `typescript` | `npm i -g eslint typescript` | frontend projects; `stop-check` runs `tsc --noEmit` |
| `golangci-lint` | `scoop install golangci-lint` | `stop-check` runs `make lint` in Go repos |
| `pnpm` | `npm i -g pnpm` | `stop-check` typechecks JS/TS repos |

`post-edit-check` and `stop-check` emit `{}` when a tool is missing, so nothing breaks — it just stops checking. Install what your projects actually use.

### Step 4 — the plugins and config (identical to Linux)

```bash
# From Git Bash:
git clone https://github.com/Shreesh-Sree/Claude-Code-Optimization.git
cd Claude-Code-Optimization
sh install.sh
```

Then inside Claude Code, `/plugin` installs **ponytail** and **shunt** from their marketplaces (both are in `settings.json` already). Ponytail specifics on Windows:

- Its hooks are Node one-liners → **node is the requirement** (Step 1).
- Its statusline has a **native PowerShell variant** (`ponytail-statusline.ps1`) — the bash one also works through Git Bash.
- Config lives at **`%APPDATA%\ponytail\config.json`** instead of `~/.config/ponytail/config.json`.
- The mode flag is `%USERPROFILE%\.claude\.ponytail-active`, same as Linux.

### Step 5 — optional infrastructure

| Thing | Windows status |
| --- | --- |
| Headroom Docker stack | Docker Desktop; same compose file. Or skip it — the `hr-strip-shim.py` runs on bare Python 3 anywhere |
| `cc-local` MCP (job queue) | Pure Python over SSH — works if you have an SSH client + the server keys |
| Ollama / local models | `winget install Ollama.Ollama`; native Windows support |
| Sandbox-dependent guards (`rm-guard`) | **Not supported natively** — run those projects in WSL 2 |
| `notify` hook | No `notify-send`/`dbus-send` on Windows; it falls back to the terminal bell. Swap in a PowerShell toast if you care |

### Windows gotchas

- **Run `install.sh` from Git Bash**, not CMD/PowerShell.
- **Line endings**: keep `*.sh` and `claude/scripts/*` LF — `git config core.autocrlf input` recommended.
- **Paths with spaces** work, but prefer project dirs without them for worktree/job-queue tooling.
- **`~` means `%USERPROFILE%`** — `~/.claude` = `C:\Users\you\.claude`. Everything (settings, backups, projects) lands there.
- **PowerShell vs CMD install commands differ**: `irm ... | iex` is PowerShell; `curl -fsSL ... -o install.cmd && install.cmd` is CMD. `&&` is not a valid separator in PowerShell 5.
