# Should the runner drive the machine, and what is the invariant that proves it?

Type: grilling
Status: open
Blocked by: 01, 03

## Question

The machine in `packages/core/src/pipeline/sequence/machine.ts` models
`scheduled → evaluating → claiming → sending → sent → scheduled` plus `ambiguous`,
`awaiting_human`, `completed` and does no I/O. The runner does not drive it: it
calls `dryRunEnrollment` for one tick's decision, then performs its own claim and
send. `claiming` and `sending` as machine states therefore protect nothing.

Decide:

- Is the runner the authority with the machine as a pure planner (today, formalized
  and tested), or does the machine become the driver and the runner a set of effect
  handlers? The former is far less work; the latter is the stronger invariant.
- Either way, state the invariant in one sentence that a test can assert — e.g.
  "for every state the machine reports, the runner's persisted row is reachable
  from it and vice versa."
- Which divergences found in round-1 scouting are real bugs versus acceptable
  runner-only concerns (rate limiting, pacing) that properly have no machine state?
- What does a property or table test look like over machine × runner states? The
  sibling map's Convex test harness decision applies here.

This ticket is the reason matt's constraint "no fix may bypass the machine" is
checkable rather than aspirational.