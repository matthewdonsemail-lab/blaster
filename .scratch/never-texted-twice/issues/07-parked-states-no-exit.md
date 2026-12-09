# 07 Parked states have no exit

Blocked by: 04 (claim release). Blocks: safe release of ambiguous claims.

**Finding.** Nothing in `convex/` sends `RECONCILE` or `RESUME`. `resumeEnrollment` guards `paused`; `applySchedule` cannot write `ambiguous`; `cancelEnrollment` destroys the record. `convex/http/sequence.ts` has no enrollment routes.

**Decision needed / proposed.**
- Machine initial state comes from persisted status (`initial: ({context}) => ...`, `machine.ts:334`). Compile and test first; xstate function-valued `initial` was only checked in `.d.ts`.
- Sibling `reconcileEnrollment` in core `dry-run.ts`, not a mode on `dryRunEnrollment`. The Convex mutation persists the machine's answer, never picks status itself.
- `applySentOutcome` gains optional `decided` so `advance()` is not computed twice.
- `wentOut:false` releases the claim (same evidence class as ticket 04).
- `awaiting-human` needs a RESUME mutation.
- Operator surface: `parkedEnrollments` query first (step text, claimedAt, lastSkipReason, attempts). Record the Telnyx message id on the ambiguous path when one exists, so a late delivery webhook can answer. Telnyx lookup is deferred.

**Tests.** reconcile end to end through `recordStep`; `awaiting-human` resume; reconcile on a non-parked row is a no-op.
