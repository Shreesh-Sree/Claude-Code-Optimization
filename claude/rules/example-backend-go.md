---
paths:
  - "backend/**/*.go"
---
- Structured error wrapping (`fmt.Errorf("...: %w", err)`); never discard, verify with `errors.Is`/`errors.As`.
- `ctx context.Context` is the explicit first parameter on every I/O, DB, and network call.
- One service at a time: `make test-svc <name>`, not the whole suite.
- New endpoint => Casbin policy entry + RLS migration in the same change.
