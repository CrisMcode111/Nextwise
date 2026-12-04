# Financial acceptance clarification

Approved by the owner on 4 December 2026 in this work session. This addendum clarifies sections 9 and 24 of `CONTROLLED_PUBLIC_BETA_CONTRACT.md`; the original contract is preserved as the authoritative historical text. It does not authorize beta activation, spending, deployment or any change to the existing authorization boundaries.

- A request rejected before its first provider execution must make zero billable provider calls, including when authentication, initial storage access, admission, reservation, claim or the first stage allowance fails.
- After a provider execution has begun, a mid-execution denial, shutdown or storage failure must make zero calls to the denied stage or any subsequent stage. Prior actual or uncertain consumption and the logical discovery allowance remain conservatively accounted for under section 10; prior calls cannot be undone.
- Each external provider stage still requires its committed execution allowance and applicable shutdown check. No automatic replay, unproven refund, expanded call budget or in-memory quota fallback is authorized.
- A failed accounting write must halt subsequent calls. Unavailable accounting is not evidence that consumption was zero. Request quotas and estimates must not be presented as a strict monetary cap.

This clarification resolves the literal conflict between the original zero-call wording and the requirements for failures after possible consumption. It does not itself establish that the full integrated acceptance matrix has passed, that provider invoices have been reconciled, or that the owner has accepted financial exposure. Those verifications and decisions remain separate release gates.
