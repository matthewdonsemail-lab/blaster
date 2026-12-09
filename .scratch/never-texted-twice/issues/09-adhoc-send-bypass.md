# 09 Ad-hoc sends bypass the gate

Sites: `apps/api/src/index.ts:561` (batch-send), `:1224` (/send), `packages/blaster-mcp/src/mcp/index.ts:781`, `packages/blaster-cli/src/cli/index.ts:1127` (conversation resolve --send). None check `isSuppressed`, write a `messages` row, or use `resolveAccountKey`; all read `process.env.TELNYX_API_KEY`. The CLI `blaster send` is a client of the API routes, not a fifth bypass.

**Decision.** Gate fails closed if Convex is unreachable.

**Order.** /send first (one recipient, Convex client exists), then batch-send with one batched `isAnySuppressed(peers)` call, then MCP and CLI delegating to /send. Same change resolves the credential through `resolveAccountKey`. What a batch *is* stays deferred; the gate does not need it.

**Tests.** Existing route tests only assert `sendMessage` args; add: suppressed number is refused and not sent, row is written.
