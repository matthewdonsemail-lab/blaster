# What is the send gate, and what is its contract?

Type: grilling
Status: open
Blocked by: 01, 02

## Question

The destination needs one function that answers "may this number be sent this
message right now, and has it already been?" — every path calls it.

Decide its shape:

- Signature and return: allow/deny plus a reason enum? Reasons are load-bearing —
  they drive log lines and operator triage.
- What inputs does it need (number, body/step, sequence, prospect) and what does
  it read (suppression row, outbound rows, live enrollments, daily cap)?
- Is it one Convex query, one internal function, or a pure function in
  `packages/core` plus a Convex read? Pure-in-core is testable without Convex, and
  the machine is already there — is the gate part of the machine's effect
  contract or a sibling of it?
- What is the concurrency story? It is a read, so two callers can pass it
  simultaneously. Which unique row write is the actual serialization point, and is
  that the same row the claim uses?
- Does the gate return "already sent this exact body" or a broader suppression
  decision? Ticket 01 and the fog note on what "the same message twice" means both
  feed this.
- The daily cap has the same read-then-write shape: `sentInLastDay` is read at plan
  time and the outbound row is written after the send, and the default is 0 (off).
  Does the cap move inside the gate, does its default change to on, and which row
  write serializes it?

Blocked by the inventory so the contract is designed against the real call sites,
and by the number-identity ticket so normalization is not re-litigated here.