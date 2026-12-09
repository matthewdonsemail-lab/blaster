# What is the full inventory of Telnyx send call sites, and which bypass the machine?

Type: research
Status: open
Blocked by:

## Question

Two surfaces send straight to Telnyx without recording the message in Convex, so
the runner's daily cap and "has replied" checks cannot see them:
`POST /messages/batch-send` (behind `blaster send --filter`) and
`POST /api/messages/send`.

Produce the complete inventory: every call site that reaches the Telnyx send
endpoint, from Convex, the API, the CLI, cron, and any script. For each, record
file:line, the caller, whether it consults suppression, whether it records an
outbound row, whether it goes through the machine, and which Telnyx credential it
uses.

Then answer: is there one send function the inventory could be collapsed onto, or
are these genuinely different sends (burst/one-off vs sequence step) that need
different answers? That distinction is what ticket 03 turns on.

Do not edit anything. Code references only.