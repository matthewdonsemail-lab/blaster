# 11 Smaller leaks

- `enrollment.ts:41-46` `.take(20)` can miss a live row; use full read.
- `enrollment.to` written raw; `stopEnrollmentsForPeer`/`prospectForPeer`/`campaignFor` match normalized peer, so STOP does not stop the enrollment until next tick (backstop `helpers.ts:132`). Normalize at the write.
- `providerEventId` may be null (`telnyx-event.ts:115`); redelivery then double-notifies. Make required or fix the comment at `conversations/mutations.ts:62`.
- Ambiguous send stores no `telnyxMessageId` (`actions.ts:449-454`), so a later delivered webhook is dropped (`applyOutboundStatus`).
- Missing test: three 429s end `failed`; send-time suppression fold at `helpers.ts:132`.
