# AGENTS-PROFILE.md - Developer Profile & Machine Details

> Split out of AGENTS.md to keep the always-loaded file lean. Reference only.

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

## 4. Local Machine Environment Details

When generating shell commands, debugging scripts, or file paths, target this workstation:
- **Operating System**: NixOS (x86_64); install packages through Nix, not apt
- **Shell**: Bash & Zsh with Starship prompt, `zoxide` (`z <dir>`), `direnv`, and `lazygit`
- **Modern CLI Tools Available**:
  - Search & Discovery: `ripgrep` (`rg`), `fd`, `broot`, `fzf`
  - HTTP & API Debugging: `httpie` (`http`), `posting` (TUI client), `grpcurl`, `mitmproxy`
  - System Telemetry: `btop`, `ncdu`, `hyperfine` (benchmarking), `nmap`
  - Databases: Native `psql` (PostgreSQL 18.6), `redis-cli`, `sqlite3`
  - Cleaners: Automated root cleanup available at `/usr/local/bin/dev-system-clean` (`cleanup`)
