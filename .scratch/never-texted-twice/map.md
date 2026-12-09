# Wayfinder map: Never texted twice, never texted without consent

<!-- wayfinder:map -->

## Destination

A stated rule, decided and enforceable in code: **no phone number is ever sent the
same message twice, and no number is sent anything after it has replied or
STOPped — on any surface.** Reaching this means the answer to "who is allowed to
send to this number, right now" is one function, every send path calls it, the
xstate sequence machine in `packages/core/src/pipeline/sequence/machine.ts` is the
only authority on sequence state, and per-account Telnyx key rotation is preserved
as a first-class, documented part of the design rather than an accident.

This map is **plan, don't do**: each ticket resolves a decision. The destination is
a decision set that can then be executed, not a merged diff.

## Notes

- Domain: the Blaster backend. Read `README.md`, `docs/send.md`, `docs/sequencer.md`
  and `docs/architecture.md` before choosing a ticket. Do not re-derive the
  objective; it is written down.
- The sibling map [Reliable pooled outbound](../reliable-pooled-outbound/map.md)
  covers pool identity, limiter vs pool budget, and thread identity under rotation.
  It is **not** this map. This map is about the send *gate*: consent, suppression
  and duplicate suppression keyed on the normalized number. Where the two touch
  (sticky sender, STOP across numbers), link rather than re-decide.
- Every session: call the Skill tool twice, for "grilling" and "domain-modeling".
- **Standing constraints from matt, not negotiable in this map:**
  - Per-account Telnyx API-key rotation **stays**. It documents what was built.
    Do not propose removing it, and do not quietly design around it.
  - The xstate machine stays the authority on sequence state. No fix may bypass
    `dryRunEnrollment`/the machine's effect contract.
  - Two separate concerns must not be conflated: *duplicate suppression* (a
    technical invariant we control) and *consent/TCPA compliance* (a legal
    question). Do not let one ticket silently decide the other.
- Preferences: read-only scouts may propose diffs; a human judge applies.
  Every decision that changes a send path gets a test.

## Decisions so far

<!-- the index: one line per closed ticket, then zoom the link for detail -->

- **04 claim release**: partly done. Released only on explicit `retryable: true` rejection (`f97a133`, branch `fix/release-claim-on-rejection`); ambiguous and absent flag keep the claim. Open: test that three 429s end `failed`.
- **Applied on branch `fix/release-claim-on-rejection` (unmerged, unpushed), 756 tests, typecheck, eslint, codegen and the convex/surfaces/naming/secrets checks green:**
  - 04: retry ceiling pinned (three 429s end `failed`).
  - 07: parked-state exits. `RESTORE` event (xstate 5.33.2 cannot guard `initial`), `settleParkedEnrollment` in core, `reconcileEnrollment` and awaiting-human `resumeEnrollment` through the machine, `parkedEnrollments`, on all five surfaces (`blaster enrollments parked|reconcile`, `blaster_parked_enrollments`, `blaster_reconcile_enrollment`, HTTP).
  - 08: the pin takes the recipient; resume of a sender-not-ready park clears the pin.
  - 01: typed `EnrollOutcome`; one live enrollment per number across sequences; `enrollRecipients` counts and stamps only new enrollments. Backfill: `normalizeEnrollmentNumbers`.
  - 09: gate on `/send` and `batch-send` (one pre-flight, 503 vs 409); batch-send skips numbers mid-sequence; MCP and CLI `resolve --send` delegate to `/api/messages/send`.
  - O: batch-send idempotency key stored in `batchSendRuns`; replay, running and key-reuse cases.
  - P: `doNotContact` recheck after the claim. A: `to` normalized at enroll.
  - 10: daily-cap counter in `claimStep`, given back on release; inert at cap 0 (default unchanged).
- **Round 5 applied:** Q (re-enroll after cancel resumes after the last step that went out, a held claim counts as sent, refused when every step went; default chosen, matt may override), `deleteSequence` cancels live enrollments, one guarded `releaseHeldClaim` (also on reply/STOP after the claim), `/send` refuses a number a live sequence owns, running batch key 409 carries `startedAt`, stale profile docs fixed.
- **Still open:**
  - Batch-run keys stuck in `running` have no operator list or clear surface (analyser #5); a TTL was rejected because replaying a half-run re-texts.
  - Gate queries loop per peer inside one Convex query; chunk in the API layer for batches over a few thousand (analyser #6).
  - Comment at `dueEnrollmentIds` that the `active` filter is load-bearing for `RESTORE`.
  - Run `normalizeEnrollmentNumbers` only after the `deleteSequence` cascade is deployed.
  - Default `dailyCapPerRecipient` is still 0 (matt's call).
  - Telnyx message lookup for operators, and recording the Telnyx id on the ambiguous path.
  - `providerEventId` null makes the reply notification dedupe a comment (R, noise only).
  - Daily cap: a cap hit inside `claimStep` happens after pool/rate capacity was reserved, so a racing loser spends one rate allowance.
  - MCP and CLI delegation have no automated test (no MCP test harness exists).
  - Deploy: the schema gains `batchSendRuns` and `recipientSendCounts`; the Convex deployment needs a push, and `normalizeEnrollmentNumbers` should be run until `isDone`.
  - The worktree resolves `@blaster/core` from the main checkout's node_modules, so MCP/CLI typecheck against new core exports only passes with a temporary path mapping or after merge.
- **Default decisions (matt may override):** (a) ad-hoc send gate fails closed when Convex is unreachable, since STOP compliance is the destination; (b) `dailyCapPerRecipient` stays `0` until matt decides, the counter is built but inert; (c) one live enrollment per number across sequences, a second is refused as `owned-by-other-sequence`.

## Round 2/3 tickets (analyser scouting at ccdf4422 + f97a133)

- [07 Parked states have no exit](issues/07-parked-states-no-exit.md): `ambiguous` and `awaiting-human` are unreachable except by cancel.
- [08 Pin ignores recipient state](issues/08-pin-ignores-recipient-state.md): `enrollment.ts:75` omits `to`.
- [09 Ad-hoc sends bypass the gate](issues/09-adhoc-send-bypass.md): four sites skip suppression, message rows, cap, rotation credentials.
- [10 Daily cap race](issues/10-daily-cap-race.md): number-keyed counter in `claimStep`.
- [11 Smaller leaks](issues/11-smaller-leaks.md)

## Not yet specified

<!-- in-scope fog: can be sensed, not yet sharp enough to ticket -->

- **What "the same message twice" means across a sequence.** Is it per
  (number, message body), per (number, sequence step), or per (number, calendar
  day)? The answer changes which rows have to be unique and it is entangled with
  the daily cap. Not yet sharp enough to ticket on its own.
- **Where the normalized E.164 number is derived and who owns it.** Enroll, send,
  inbound STOP, Twenty import and CLI input all format numbers differently. Is
  there one `normalizeE164` in `packages/core` with a single owner, or per-surface
  normalization reconciled at read time? Depends on the answer to the identity
  ticket.
- **What a batch/one-off send is *for*, once it goes through the gate.** It is
  currently a bulk path with its own eligibility filter and its own idempotency
  story. If it must become a sequence enrollment under the hood, is it one
  ephemeral sequence, or a distinct send kind the machine understands? Depends on
  what the gate ticket concludes about the send path inventory.
- **How a human resolves the states that park a number** (`ambiguous`,
  `awaiting_human`, `pool-empty`, and today also a stale `SENDING`). Is there one
  operator surface with one vocabulary, and what does the operator need to see to
  decide retry-vs-release confidently? A timed-out send may already have been
  accepted by Telnyx, and the operator cannot currently tell.
- **Whether the rotation design needs its own consent story.** Rotating accounts and
  sender numbers means a STOP matched against one number must still stop the
  person reached from another. Peer-wide suppression is decided in the sibling
  map; whether rotation also affects *evidence* of consent (which number a person
  opted in through) is not yet sharp.
- **Migration shape.** Existing `SENDING` rows, existing enrollments without a
  normalized number, existing `messages` rows with no daily-cap index: whether this
  ships as a backfill migration, a lazy normalization on read, or a hard cutover
  is fog until the schema ticket settles the index story.

## Out of scope

<!-- work beyond the destination; closed, never graduates -->

- Legal advice. Whether cold SMS to scraped numbers is TCPA-permitted is a
  question for a lawyer; this map assumes the conservative answer and designs
  for opt-in. Ticket 06 records the question, it does not answer it legally.
- Carrier/10DLC brand and campaign registration, Telnyx account procurement, and
  number-pool sizing economics. Separate operational work.
- Inbound pipeline correctness (transcription, enrichment) beyond STOP and reply
  suppression.
- Deleting the rotation design, in any form, at any point.