# Can a permanently-held claim be released without risking a duplicate?

Type: grilling
Status: partly done (f97a133); three-429 test open
Blocked by: 03

## Question

`claimStep` writes a unique `enrollmentId:cursor` row before the send. If the send
fails retryably (rate limit, 5xx) the claim is never released, so the retry
scheduled by `recordStep` can never win and the step is silently dropped forever.
If the outcome was ambiguous (timeout), Telnyx may already have accepted the
message, so releasing the claim would risk a duplicate.

Decide:

- Which failure classes are definitely-not-sent versus ambiguous? That
  classification is the whole ticket — is it derivable from the error, or must the
  Telnyx client classify explicitly?
- What does a release look like — delete the claim, or a TTL/expiry on it, or a
  claim state machine with its own states?
- What stops a released-then-ambiguous send from being claimed by a second tick?
- Does the claim state belong in the xstate machine (as new states/transitions on
  the claim) or beside it in persistence?
- Is "permanently parked, operator resolves" a defensible destination instead? If
  so, what must the operator be shown — the fog note on the human-resolve surface
  is downstream of this answer.

State explicitly whether the current silent-drop behaviour is a bug or a
deliberate safety choice being kept.