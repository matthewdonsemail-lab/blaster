# What is the consent basis for each send, recorded where?

Type: research
Status: open
Blocked by: 02

## Question

Suppression (STOP) and reply are technical invariants we control. Consent is not.
Today the system assumes opt-in but records no evidence of it: enroll takes a
prospect, not an opt-in.

Produce a factual write-up, not a legal opinion:

- For each send call site from ticket 02, what is the claimed basis for contacting
  that number today, and is that basis recorded anywhere in the schema?
- What consent/opt-in evidence fields would need to exist for each, and where in
  the data model?
- What does CTIA/Telnyx acceptable-use and TCPA actually require to be documented
  for a campaign, with citations to the primary sources? Where does the current
  design fail those requirements?
- What is the cost of going opt-in-only for the batch-send path specifically — does
  it become useless, or does it need a different offer?

Deliverable: a table of send surface × claimed basis × evidence recorded × gap,
plus a cited requirements summary. Route the legal judgement to matt's lawyer; this
ticket establishes only what the system can and cannot show today.