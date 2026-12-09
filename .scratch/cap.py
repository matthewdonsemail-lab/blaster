def edit(p, pairs):
    s = open(p, encoding='utf-8', newline='').read()
    nl = '\r\n' if s.count('\r\n') > s.count('\n') / 2 else '\n'
    for a, b in pairs:
        a = a.replace('\n', nl)
        b = b.replace('\n', nl)
        assert a in s, (p, a[:60])
        s = s.replace(a, b, 1)
    open(p, 'w', encoding='utf-8', newline='').write(s)


edit('convex/schema/sequences.ts', [('''  }).index("enrollmentCursor", ["enrollmentId", "cursor"]),
};''', '''  }).index("enrollmentCursor", ["enrollmentId", "cursor"]),

  /**
   * How many messages a number has been granted in its current window.
   *
   * One row per recipient number, updated in place. A counter rather than a
   * count of `messages` because the cap has to be taken in the same transaction
   * that claims the step: reading the log and writing the log are separated by
   * the send, so two enrollments for one number both read zero and both send.
   * The shape mirrors `poolNumbers.sentToday` / `dayStartedAt`, the same window
   * problem on the sending side. Inert while `dailyCapPerRecipient` is 0.
   */
  recipientSendCounts: defineTable({
    /** Normalized E.164 recipient. */
    to: v.string(),
    /** When the current window opened; rolled forward after a day. */
    dayStartedAt: v.number(),
    count: v.number(),
  }).index("to", ["to"]),
};''')])

edit('convex/sequence/types.ts', [('''  | {
      claimed: false;
      reason: "no-longer-active" | "cursor-moved" | "already-claimed";
    };''', '''  | {
      claimed: false;
      reason: "no-longer-active" | "cursor-moved" | "already-claimed";
    }
  /** The recipient's daily cap is spent. A deferral, not a lost race: the step is still owed. */
  | { claimed: false; reason: "daily-cap-reached"; retryAfter: number };''')])

edit('convex/sequence/model.ts', [
    ('import { stepsInOrder } from "./utils.js";', '''import { stepsInOrder } from "./utils.js";
import { normalizePhoneNumber } from "../../packages/core/src/conversation/history/helpers/pair.js";

const DAY_MS = 24 * 60 * 60 * 1000;

/**
 * Take one message of a recipient's daily allowance, or report the cap spent.
 *
 * Called inside `claimStep`, so it is atomic with the claim. Every grant counts,
 * including the re-take of a released claim, and `giveBackRecipientCapacity`
 * returns exactly one when a claim is released; otherwise the counter is wrong
 * in both directions.
 */
export async function takeRecipientCapacity(
  ctx: MutationCtx,
  to: string,
  cap: number,
  now: number,
): Promise<{ granted: true } | { granted: false; retryAfter: number }> {
  const key = normalizePhoneNumber(to);
  const row = await ctx.db
    .query("recipientSendCounts")
    .withIndex("to", (q) => q.eq("to", key))
    .first();
  const windowOpen = row !== null && now - row.dayStartedAt < DAY_MS;
  const count = windowOpen ? row.count : 0;
  if (count >= cap) {
    // Retry when the window that is full rolls over.
    return { granted: false, retryAfter: row.dayStartedAt + DAY_MS };
  }
  if (!row) await ctx.db.insert("recipientSendCounts", { to: key, dayStartedAt: now, count: 1 });
  else await ctx.db.patch("recipientSendCounts", row._id, windowOpen ? { count: count + 1 } : { dayStartedAt: now, count: 1 });
  return { granted: true };
}

/** Return one message of allowance: the claim that took it was released because nothing went out. */
export async function giveBackRecipientCapacity(ctx: MutationCtx, to: string, now: number): Promise<void> {
  const key = normalizePhoneNumber(to);
  const row = await ctx.db
    .query("recipientSendCounts")
    .withIndex("to", (q) => q.eq("to", key))
    .first();
  if (row && row.count > 0 && now - row.dayStartedAt < DAY_MS) {
    await ctx.db.patch("recipientSendCounts", row._id, { count: row.count - 1 });
  }
}'''),
    ('''    if (claim) await ctx.db.patch("sequenceSendClaims", claim._id, { releasedAt: decision.at });
  }''', '''    if (claim) {
      await ctx.db.patch("sequenceSendClaims", claim._id, { releasedAt: decision.at });
      if (enrollment.to) await giveBackRecipientCapacity(ctx, enrollment.to, decision.at);
    }
  }'''),
])

edit('convex/sequence/mutations.ts', [
    ('import { applySentOutcome, draftFromArgs, settleParked } from "./model.js";',
     'import {\n  applySentOutcome,\n  draftFromArgs,\n  giveBackRecipientCapacity,\n  settleParked,\n  takeRecipientCapacity,\n} from "./model.js";'),
    ('''    if (existing) {
      if (existing.releasedAt === undefined) return { claimed: false, reason: "already-claimed" };
      // Released after a definite retryable rejection, so the retry may present
      // the same key again. Patched rather than re-inserted to keep one row per step.
      await ctx.db.patch("sequenceSendClaims", existing._id, { releasedAt: undefined });
      return { claimed: true, reason: null };
    }''', '''    if (existing && existing.releasedAt === undefined) return { claimed: false, reason: "already-claimed" };

    // The per-recipient daily cap, taken in this transaction so it is atomic with
    // the claim. It is taken for every grant, including the re-take of a released
    // claim below, and given back where a claim is released. No claim row is
    // written when the cap is spent, so the step stays owed and the caller
    // reschedules it.
    const sequence = await ctx.db.get("sequences", enrollment.sequenceId);
    const cap = sequence?.options?.dailyCapPerRecipient ?? 0;
    if (cap > 0 && enrollment.to) {
      const capacity = await takeRecipientCapacity(ctx, enrollment.to, cap, Date.now());
      if (!capacity.granted) {
        return { claimed: false, reason: "daily-cap-reached", retryAfter: capacity.retryAfter };
      }
    }

    if (existing) {
      // Released after a definite retryable rejection, so the retry may present
      // the same key again. Patched rather than re-inserted to keep one row per step.
      await ctx.db.patch("sequenceSendClaims", existing._id, { releasedAt: undefined });
      return { claimed: true, reason: null };
    }'''),
    ('''        if (claim) await ctx.db.patch("sequenceSendClaims", claim._id, { releasedAt: Date.now() });''',
     '''        if (claim) {
          await ctx.db.patch("sequenceSendClaims", claim._id, { releasedAt: Date.now() });
          // The claim took one message of the recipient's daily allowance; nothing
          // went out, so it goes back with the claim.
          if (enrollment.to) await giveBackRecipientCapacity(ctx, enrollment.to, Date.now());
        }'''),
])

edit('convex/sequence/actions.ts', [('''    if (!claim.claimed) {
      return { kind: "not-claimed", reason: claim.reason ?? "lost" };''', '''    if (!claim.claimed) {
      if (claim.reason === "daily-cap-reached") {
        // A deferral, not a lost race: nothing was claimed and the step is still
        // owed, so it is rescheduled or it would return on every tick.
        await ctx.runMutation(internal.sequence.mutations.applySchedule, {
          enrollmentId: enrollment._id,
          status: "active",
          nextDueAt: claim.retryAfter,
          lastSkipReason: "daily-cap-reached",
          attempts: enrollment.attempts ?? 0,
        });
        return { kind: "sentinel", reason: "daily-cap-reached" };
      }
      return { kind: "not-claimed", reason: claim.reason ?? "lost" };''')])
