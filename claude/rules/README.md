# Scoped rules

Rules here load only when Claude is working in the matching paths (`paths:` frontmatter).
Use them instead of growing the global `CLAUDE.md` — a rule that only matters in one
part of the codebase should not tax every session.

Example:

```markdown
---
paths:
  - "backend/services/**/*.go"
---
- Every new endpoint needs a Casbin policy entry and an RLS migration.
- Run `make test-svc <name>` for one service, not the whole suite.
```
