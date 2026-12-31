---
paths:
  - "frontend/**/*.ts", "frontend/**/*.tsx"
---
- Strict TypeScript; no `any` — prefer `unknown` with narrowing.
- The frontend is a thin BFF over the gateway; business logic lives in the services.
- Run `pnpm vitest run <file>` for one test, `pnpm tsc --noEmit` to typecheck.
