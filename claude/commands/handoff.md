---
description: Compresses the current session state into a clean handoff summary and clears obsolete context for a fresh turn.
---

Generate a concise handoff document summarizing:
1. **Goal**: The primary objective and current milestone.
2. **Current State**: Exact files modified, working state, and passing/failing tests.
3. **Decisions Made**: Architectural choices or patterns established.
4. **Next Steps**: The immediate next 2-3 atomic actions required.

Save the result to `.claude/handoff.md` or output directly, and prompt the user to run `/compact` or `/clear` to resume with a fresh 0-token context.
