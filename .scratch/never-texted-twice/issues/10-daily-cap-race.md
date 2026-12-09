# 10 Daily cap is a read-then-write race

**Finding.** `sentInLastDay` is read at plan time and the row written after send; two enrollments for one number both pass. Default `dailyCapPerRecipient` is `0` (no cap).

**Proposed.** New table `recipientSendCounts {to, dayStartedAt, count}` index `to`, incremented inside `claimStep`. Decrement where a claim is released (ticket 04). `actions.ts:370` must reschedule on `daily-cap-reached` or it spins every tick. Inert at 0, default change is matt's call.

**Test.** Two enrollments, one number, cap 1: second claim loses, one claim row exists. Plus window rollover.
