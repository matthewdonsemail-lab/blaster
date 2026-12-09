# 08 Pin ignores recipient state

**Finding.** `enrollment.ts:75` `availableSender(ctx, poolId, enrolledAt)` omits `recipientPhone` (signature accepts it: `pool/helpers.ts:152-157`). A wrong-state pin then fails `stateMismatch` (`actions.ts:114`), parks `awaiting-human`, leaves the due index, and cannot be resumed (see 07).

**Proposed.** Pass the normalized `to`. Land with ticket 01 so the argument is normalized. Test: Chicago recipient pins a Chicago number.

**Open.** A pinned number later removed from the pool or burned is never re-checked for pool membership. Decide: park (current) or repin.
