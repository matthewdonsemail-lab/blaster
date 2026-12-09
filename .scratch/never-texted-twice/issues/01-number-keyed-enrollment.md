# Is a number-keyed live-enrollment check possible on the current schema?

Type: grilling
Status: open
Blocked by:

## Question

Duplicate sends happen because enrollment identity is
`(sequence, recipientId)` rather than the phone number, so the same number under
two prospect ids — or in two sequences — runs two sequences in parallel.

Decide: can a live-enrollment check keyed on normalized E.164 be added to the
current schema and indexes, or does it require a migration?

Specifically:

- What index does the check need, and does the current schema have it or can it
  be added additively?
- Where is `to` normalized, and where must it be normalized so the check is
  reliable (enroll writes it, `stopEnrollmentsForPeer` reads it raw)?
- Which enrollment states count as "live" — `active`, `paused`, `ambiguous`,
  `awaiting_human` — and does a `SENDING` prospect count?
- The enroll path is read-then-insert. Is the check strong enough there, or must
  it move to an atomic claim at the number?
- Re-enrolling a *finished* number: explicit allow-re-run flag, or current
  default?

Answer with a chosen shape, the index list it needs, and the migration cost if
any. Link [Reliable pooled outbound](../reliable-pooled-outbound/map.md) rather
than re-deciding peer identity if the answer lands on suppression semantics.

## Round 3 decision
Return type `EnrollOutcome = enrolled | already-enrolled | owned-by-other-sequence{sequenceId}`. Public `enroll` keeps returning the id; `enrollInternal` and `enrollRecipients` (`actions.ts:597-616`) use the union and count only `enrolled`. Normalize `to` once at the write; `normalizePhoneNumber` returns the trimmed input for garbage, so the check never skips. Rewrite `enrollment-lifecycle.test.ts:25`. Check `blaster-cli/src/cli/enrollments.ts` before applying.
