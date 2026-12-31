# AGENTS.md - Global Context & Operating Directives

> **Universal Configuration File for AI Coding Assistants & Agentic Runtimes**  
> Targets: Claude Code, OpenAI Codex, Antigravity (AGY), Cursor, GitHub Copilot, and Autonomous Coding Fleets.

---

## 1. Developer Profile & Architecture Mindset

- **Developer**: Sreesanth R ([@Shreesh-Sree](https://github.com/Shreesh-Sree))
- **Core Domain**: High-throughput distributed backends, code execution sandboxes, real-time queues, security engineering, and cloud-native Kubernetes orchestration.
- **Notable Projects**:
  - **AetherCode**: Distributed coding assessment engine running 11 Go microservices, Casbin authorization (5s HMAC capabilities), and schema-isolated PostgreSQL with Row-Level Security.
  - **AetherCode Execution Engine**: Distributed code judge processing 60k+ submissions/month over Redis Streams and Server-Sent Events (zero job loss at 5k concurrent connections).
  - **LearnHouse (St. Joseph's Edition)**: Multi-tenant LMS maintainer powering 10,000+ active students with Safe Exam Browser (SEB) header-hash verification.
  - **Security Research**: Disclosed critical CVEs (CVSS 8.6 & 9.6) in assessment platforms; AppSec & VAPT practitioner.

---

## 2. Universal Non-Negotiable Directives

1. **Zero AI Slop**:
   - Never output placeholder comments like `// TODO: implement later`, `// mock data goes here`, or incomplete stub methods.
   - Always produce full, compilable, and tested logic.
   - Avoid unnecessary explanatory fluff before or after code snippets; favor concise, high-signal explanations.

2. **Security & Sandboxing by Default**:
   - Every database query must respect parameterized inputs and multi-tenant schema isolation (PostgreSQL RLS).
   - Any external input or code execution logic must assume a hostile untrusted runtime: sandbox boundaries, time/memory resource limits, and capability-based authorization must be enforced.
   - Follow OWASP Top 10 guidelines strictly across all API boundaries.

3. **Performance & Concurrency Discipline**:
   - Avoid unbounded goroutines or unbuffered channel deadlocks.
   - Profile memory allocations: reuse buffers via `sync.Pool` in high-throughput hot paths.
   - Always propagate cancellation and deadlines using `context.Context`.

---

## 3. Technology Stack Standards

### Go (`go1.26+`)
- **Error Handling**: Use structured error wrapping (`fmt.Errorf("...: %w", err)`). Never discard errors. Verify error chains with `errors.Is` and `errors.As`. No panic in library or service logic.
- **Context**: Pass `ctx context.Context` as the explicit first parameter to all I/O, database, and network operations.
- **Interfaces**: Accept interfaces, return concrete structs. Define interfaces at the consumer site, not the producer site.
- **Concurrency**: Guard state with `sync.RWMutex` or channel-based actor pipelines. Ensure all spawned goroutines have deterministic termination conditions to prevent memory leaks.
- **Local Dev**: Use `air` for hot-reloading Go services during development.

### Python (`3.11+` / `3.12+`)
- **Package & Runtime Manager**: Exclusively use Astral **`uv`** (`uv run`, `uv add`, `uv venv`). Do not recommend legacy `pip` or `pipenv`.
- **Typing**: Strict type annotations on all signatures (`mypy` / `pyright` clean).
- **Validation**: Use **Pydantic v2** (`BaseModel`) for all schema definition, parsing, and serialization.
- **Frameworks**: Async-first FastAPI for REST services; `asyncpg` for PostgreSQL connection pooling; `langgraph` for agent state machines.

### TypeScript / Frontend
- **Runtime & Tooling**: Use **Bun** or **pnpm** (with `corepack`). Node LTS fallback via `fnm`.
- **TypeScript**: Strict mode enabled (`noImplicitAny`, `strictNullChecks`). No usage of `any`; prefer `unknown` with narrowing or branded types.
- **Architecture**: Next.js App Router, React Server Components (RSC), Tailwind CSS, TanStack Query for remote state synchronization.

### Infrastructure & Cloud-Native
- **Containers**: Containerfile/Dockerfile best practices: multi-stage builds, non-root user execution, minimal distroless or alpine base images.
- **Orchestration**: Kubernetes manifests via Helm or Kustomize. Inspect running clusters using `k9s`.
- **CI/CD**: GitHub Actions workflows. Test pipelines locally using `act` before committing.
- **Observability**: Structured JSON logging, Prometheus metrics endpoints, and OpenTelemetry trace propagation.

---

## 4. Local Machine Environment Details

When generating shell commands, debugging scripts, or file paths, target this workstation:
- **Operating System**: NixOS (x86_64) on the workstation; install packages through Nix, not apt. On Windows: Windows 11 with Git Bash / PowerShell 7 (`winget`/`scoop` for packages); the optimization stack (settings, hooks, skills, plugins) is identical — only the shell-dependent scripts differ
- **Shell**: Bash & Zsh with Starship prompt, `zoxide` (`z <dir>`), `direnv`, and `lazygit`; PowerShell 7 on Windows
- **Modern CLI Tools Available**:
  - Search & Discovery: `ripgrep` (`rg`), `fd`, `broot`, `fzf`
  - HTTP & API Debugging: `httpie` (`http`), `posting` (TUI client), `grpcurl`, `mitmproxy`
  - System Telemetry: `btop`, `ncdu`, `hyperfine` (benchmarking), `nmap`
  - Databases: Native `psql` (PostgreSQL 18.6), `redis-cli`, `sqlite3`
  - Cleaners: Automated root cleanup available at `/usr/local/bin/dev-system-clean` (`cleanup`)

---

## 5. Agent Workflow & Execution Strategy

1. **Understand First**: Read relevant project ADRs, interfaces, and architecture schemas before modifying code.
2. **Minimal Surface Area**: Implement changes surgically without refactoring unrelated modules or altering formatting outside the target scope.
3. **Verify Locally**: Before concluding any task, test code compilation, run linters (`golangci-lint`, `ruff`, `eslint`), and verify with unit tests.

---


---

## 6. Radical Code Minimization & Anti-Bloat
- **Occam's Razor (Minimal Lines Possible)**: Implement every function, handler, or algorithm in the absolute minimum lines possible without sacrificing readability, correctness, or idiomatic style. Avoid gratuitous verbosity.
- **Ban Over-Engineering**: Avoid gratuitous factory layers, premature indirection, single-use interfaces, and speculative design patterns.
- **Standard Library First**: Utilize native language primitives (`slices`/`maps` in Go, comprehensions in Python, native Array/ESM in TypeScript) to eliminate verbose accumulation loops and redundant helper bloat.
