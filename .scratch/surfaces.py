def edit(p, pairs):
    s = open(p, encoding='utf-8', newline='').read()
    for a, b in pairs:
        assert a in s, (p, a[:60])
        s = s.replace(a, b, 1)
    open(p, 'w', encoding='utf-8', newline='').write(s)


edit('packages/core/src/blaster/api/types.ts', [('''export interface EnrollmentActionResult {
  status: string;''', '''/** An enrollment parked for a person; see `GET /api/enrollments/parked`. The number is masked. */
export interface ParkedEnrollment {
  enrollmentId: string;
  sequenceId: string;
  status: "ambiguous" | "awaiting-human";
  cursor: number;
  to: string | null;
  /** The step the person is deciding about. */
  stepText: string | null;
  lastSkipReason: string | null;
  lastErrorCode: string | null;
  attempts: number;
  lastSentAt: number | null;
  /** When the unknown request was made, if a claim was recorded. A timeout is a guess, not a fact. */
  claimedAt: number | null;
  enrolledAt: number;
}

export interface EnrollmentActionResult {
  status: string;''')])

edit('packages/core/src/blaster/api/helpers/client.ts', [
    ('  type EnrollResult,', '  type EnrollResult,\n  type ParkedEnrollment,'),
    ('''  /** Resume a paused enrollment. */
  resumeEnrollment(enrollmentId: string): Promise<EnrollmentActionResult>;''', '''  /** Resume a paused or awaiting-human enrollment. */
  resumeEnrollment(enrollmentId: string): Promise<EnrollmentActionResult>;
  /** Say whether an ambiguous send reached the carrier; the machine decides what follows. */
  reconcileEnrollment(enrollmentId: string, wentOut: boolean): Promise<EnrollmentActionResult>;
  /** Enrollments parked for a person: ambiguous sends and awaiting-human. */
  parkedEnrollments(sequenceId?: string): Promise<ParkedEnrollment[]>;'''),
    ('''    sequenceLifecycle(sequenceId) {
      return get<''', '''    reconcileEnrollment(enrollmentId, wentOut) {
      return post<EnrollmentActionResult>(`/api/enrollments/${encodeURIComponent(enrollmentId)}/reconcile`, { wentOut });
    },

    async parkedEnrollments(sequenceId) {
      const body = await get<{ enrollments: ParkedEnrollment[] }>(
        "/api/enrollments/parked",
        sequenceId === undefined ? {} : { sequenceId },
      );
      return body.enrollments;
    },

    sequenceLifecycle(sequenceId) {
      return get<'''),
])

edit('packages/core/src/blaster/capabilities/helpers/registry.ts', [('''  {
    id: "sequences.setPool",''', '''  {
    id: "enrollments.reconcile",
    resource: "enrollments",
    operation: "reconcileEnrollment",
    title: "Reconcile an ambiguous send",
    description: "Say whether an ambiguous send reached the carrier; the sequence machine decides what follows.",
    mutating: true,
    intendedSurfaces: ["convex", "http", "client", "cli", "mcp"],
    mappings: {
      convex: "api.sequence.mutations.reconcileEnrollment",
      http: "POST /api/enrollments/:id/reconcile",
      client: "reconcileEnrollment",
      cli: "blaster enrollments reconcile",
      mcp: "blaster_reconcile_enrollment",
    },
  },
  {
    id: "enrollments.parked",
    resource: "enrollments",
    operation: "parkedEnrollments",
    title: "List parked enrollments",
    description: "Enrollments waiting for a person: ambiguous sends and awaiting-human, with the step text.",
    mutating: false,
    intendedSurfaces: ["convex", "http", "client", "cli", "mcp"],
    mappings: {
      convex: "api.sequence.queries.parkedEnrollments",
      http: "GET /api/enrollments/parked",
      client: "parkedEnrollments",
      cli: "blaster enrollments parked",
      mcp: "blaster_parked_enrollments",
    },
  },
  {
    id: "sequences.setPool",''')])

edit('apps/api/src/lib/convex/helpers/client.ts', [('''export async function sequenceLifecycle(''', '''export async function reconcileEnrollment(enrollmentId: string, wentOut: boolean) {
  return poolCall(async () =>
    convexClient()!.mutation(api.sequence.mutations.reconcileEnrollment, {
      enrollmentId: enrollmentId as Id<"sequenceEnrollments">,
      wentOut,
    }),
  );
}

export async function parkedEnrollments(sequenceId?: string) {
  return poolCall(async () =>
    convexClient()!.query(api.sequence.queries.parkedEnrollments, {
      ...(sequenceId ? { sequenceId: sequenceId as Id<"sequences"> } : {}),
    }),
  );
}

export async function sequenceLifecycle(''')])
edit('apps/api/src/lib/convex/index.ts', [('  resumeEnrollment,\n', '  resumeEnrollment,\n  reconcileEnrollment,\n  parkedEnrollments,\n')])
edit('apps/api/src/index.ts', [
    ('  resumeEnrollment,\n', '  resumeEnrollment,\n  reconcileEnrollment,\n  parkedEnrollments,\n'),
    ('''/**
 * Get 10DLC compliance and carrier readiness snapshot for a phone number.
 */''', '''/** Enrollments waiting for a person: ambiguous sends and awaiting-human. Numbers are masked. */
pools.get("/enrollments/parked", requireOperator, async (c) => {
  const result = await parkedEnrollments(c.req.query("sequenceId") || undefined);
  if (result.status === "not-configured") return c.json({ error: "CONVEX_URL is not configured" }, 503);
  if (result.status === "failed") return c.json({ error: "Failed to list parked enrollments", detail: result.error }, 502);
  return c.json({ enrollments: result.value });
});

/** A person's decision about an ambiguous send: did it reach the carrier. */
pools.post("/enrollments/:id/reconcile", requireOperator, async (c) => {
  const body = (await c.req.json().catch(() => null)) as { wentOut?: unknown } | null;
  if (typeof body?.wentOut !== "boolean") return c.json({ error: "wentOut (true or false) is required" }, 400);
  const result = await reconcileEnrollment(c.req.param("id"), body.wentOut);
  if (result.status === "not-configured") return c.json({ error: "CONVEX_URL is not configured" }, 503);
  if (result.status === "failed") return c.json({ error: "Failed to reconcile the enrollment", detail: result.error }, 502);
  return c.json(result.value);
});

/**
 * Get 10DLC compliance and carrier readiness snapshot for a phone number.
 */'''),
])

edit('packages/blaster-cli/src/cli/index.ts', [
    ('''  { id: "enrollments.resume",''', '''  { id: "enrollments.reconcile", cli: "blaster enrollments reconcile", mcp: "blaster_reconcile_enrollment", http: "POST /api/enrollments/:id/reconcile" },
  { id: "enrollments.parked", cli: "blaster enrollments parked", mcp: "blaster_parked_enrollments", http: "GET /api/enrollments/parked" },
  { id: "enrollments.resume",'''),
    ('   enrollments cancel|pause|resume  Act on', '   enrollments cancel|pause|resume|reconcile|parked  Act on'),
])

edit('packages/blaster-cli/src/cli/enrollments.ts', [
    (''' * cancel is for good; pause keeps the place and resume puts it back, due now.
 */''', ''' * cancel is for good; pause keeps the place and resume puts it back, due now.
 * parked lists what is waiting for a person; reconcile settles an ambiguous send.
 */'''),
    ('''  resume <id>                     Put a paused enrollment back, due now
''', '''  resume <id>                     Put a paused or awaiting-human enrollment back, due now
  parked [--sequence <id>]        List enrollments waiting for a person
  reconcile <id> --went-out       Say the ambiguous send reached the carrier; the cursor advances
  reconcile <id> --not-sent       Say it did not; the step is owed again and its claim is released
'''),
    ('const ACTIONS = new Set(["cancel", "pause", "resume"]);', 'const ACTIONS = new Set(["cancel", "pause", "resume", "reconcile", "parked"]);'),
    ('''  if (!id) {
    console.error(''', '''  if (action === "parked") return parkedMain(flags, json, root);
  if (!id) {
    console.error('''),
    ('''    const reason = typeof flags.get("reason")''', '''    if (action === "reconcile") {
      const wentOut = flags.get("went-out") === true;
      const notSent = flags.get("not-sent") === true;
      if (wentOut === notSent) {
        console.error(`blaster enrollments reconcile: pass exactly one of --went-out or --not-sent\\n${ENROLLMENTS_USAGE}`);
        return 1;
      }
      const reconciled = await client.reconcileEnrollment(id, wentOut);
      console.log(json ? JSON.stringify(reconciled, null, 2) : `Enrollment is now ${reconciled.status}.`);
      return 0;
    }
    const reason = typeof flags.get("reason")'''),
])
s = open('packages/blaster-cli/src/cli/enrollments.ts', encoding='utf-8', newline='').read()
s = s.rstrip() + '''

async function parkedMain(flags: CliFlags, json: boolean, root: string): Promise<number> {
  const client = await liveClient(flags, json, root, "enrollments");
  if (typeof client === "number") return client;
  try {
    const sequence = flags.get("sequence");
    const rows = await client.parkedEnrollments(typeof sequence === "string" ? sequence : undefined);
    if (json) {
      console.log(JSON.stringify(rows, null, 2));
      return 0;
    }
    if (rows.length === 0) {
      console.log("Nothing is waiting for a person.");
      return 0;
    }
    for (const row of rows) {
      const claimed = row.claimedAt === null ? "" : `, claimed ${new Date(row.claimedAt).toISOString()}`;
      console.log(`${row.enrollmentId}  ${row.status}  ${row.to ?? "-"}  step ${row.cursor}: ${row.stepText ?? "(unknown)"}`);
      console.log(`    ${row.lastSkipReason ?? "no reason recorded"}, ${row.attempts} attempt(s)${claimed}`);
    }
    console.log("\\nAn ambiguous send: reconcile <id> --went-out or --not-sent. A timeout is a guess; check Telnyx first.");
    console.log("An awaiting-human enrollment: fix what blocked it, then resume <id>.");
    return 0;
  } catch (error) {
    console.error(`blaster enrollments: ${error instanceof BlasterApiError ? `${error.message} (${error.status})` : error instanceof Error ? error.message : String(error)}`);
    return 1;
  }
}
'''
open('packages/blaster-cli/src/cli/enrollments.ts', 'w', encoding='utf-8', newline='').write(s)

edit('packages/blaster-mcp/src/mcp/index.ts', [
    ('''  {
    name: "blaster_sequence_lifecycle",''', '''  {
    name: "blaster_parked_enrollments",
    description:
      "List enrollments waiting for a person: ambiguous sends (the carrier outcome is unknown) and awaiting-human (the machine could not place the send), with the step text. Numbers are masked.",
    inputSchema: {
      type: "object",
      properties: { sequenceId: { type: "string", description: "Only this sequence." } },
      additionalProperties: false,
    },
  },
  {
    name: "blaster_reconcile_enrollment",
    description:
      "Settle an ambiguous send: wentOut true means the message reached the carrier (the cursor advances), false means it did not (the step is owed again and its claim is released). A timeout is a guess; check Telnyx before deciding.",
    inputSchema: {
      type: "object",
      properties: {
        enrollmentId: { type: "string", description: "The enrollment id." },
        wentOut: { type: "boolean", description: "True if the send reached the carrier." },
      },
      required: ["enrollmentId", "wentOut"],
      additionalProperties: false,
    },
  },
  {
    name: "blaster_sequence_lifecycle",'''),
    ('''    case "blaster_sequence_lifecycle": {''', '''    case "blaster_parked_enrollments": {
      try {
        const rows = await blasterApi().parkedEnrollments(typeof args.sequenceId === "string" ? args.sequenceId : undefined);
        return { text: `${rows.length} enrollment(s) waiting for a person.`, structured: { enrollments: rows } };
      } catch (error) {
        return { text: describeApiError(error) };
      }
    }

    case "blaster_reconcile_enrollment": {
      const enrollmentId = typeof args.enrollmentId === "string" ? args.enrollmentId : "";
      if (!enrollmentId) return { text: "enrollmentId is required." };
      if (typeof args.wentOut !== "boolean") return { text: "wentOut (true or false) is required." };
      try {
        const result = await blasterApi().reconcileEnrollment(enrollmentId, args.wentOut);
        return { text: `Enrollment is now ${result.status}.`, structured: result };
      } catch (error) {
        return { text: describeApiError(error) };
      }
    }

    case "blaster_sequence_lifecycle": {'''),
])
