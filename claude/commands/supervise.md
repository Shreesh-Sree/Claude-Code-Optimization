---
description: Frontier-model supervision pass over recent local/haiku worker changes (review, security check, simplify, verify tests).
---

Perform a strict frontier-model supervision pass over the current uncommitted changes (`git diff`):

1. Inspect `git status -s` and `git diff` (or targeted line ranges if large).
2. Check for:
   - Logic bugs, race conditions, unhandled errors, or missing context propagation.
   - Security flaws (IDOR, injection, SSRF, missing auth/validation).
   - Over-engineering, dead code, or duplicated logic.
3. Fix any issues directly with minimal, idiomatic edits.
4. Delegate verification to `test-runner` for targeted tests/linters and report only pass/fail + concise findings.
