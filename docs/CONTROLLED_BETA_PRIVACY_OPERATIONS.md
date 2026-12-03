# Controlled beta privacy operations — incomplete, not approved for production

This procedure describes the application functionality currently implemented. It is not approval to operate on production data, a complete erasure procedure, or a legal retention determination. Registration and paid discovery remain disabled pending the contract's release gates.

## Selected application-data erasure

The owner must first verify the requester and the exact immutable Supabase user UUID through an independently approved process. Preserve an export only when appropriate and authorized; exported files contain personal data. In the owner interface, enter that UUID in **Account application data erasure**, review the scope and confirm. Do not execute this action against a real account without the required authorization.

The first operation revokes the account and audits the request. A revoked account with an erasure request cannot be returned to the queue through normal administration and cannot submit feedback. If a discovery is reserved, running or awaiting clarification, the operation returns `pending_execution`; wait for it to finish or for the existing expiry reconciliation to run, then retry. Revocation cannot cancel an already incurred provider charge. Do not force a refund or erase uncertain consumption.

Each subsequent operation removes up to 100 feedback events, their current-evaluation entries and their investigation links, recording the count in the audit. Repeat after a `more` result. When no feedback remains, the operation removes recommendation metadata and replaces the stored project digest and discovery idempotency keys, then records completion. A repeated completed request is a no-op. Revocation, removal and their audit records are transactional per operation.

**Remaining data:** the Supabase Auth identity, beta user UUID, discovery and attempt records, provider-usage reports, usage counts, dates, cost metadata and audit records remain. Investigation and evolution text may contain information requiring case-by-case review; removing links does not automatically erase that text. Browser-local projects and downloaded files are outside this operation. Backups and provider-held data require separate review. These records are potentially personal data. Their justified basis, scope, retention duration and provider procedures are not yet established. Do not represent the result as complete account deletion or anonymization.

## Auth identity: preparation and separate owner operation

After selected application-data erasure completes, enter the same UUID and use **Check readiness for Auth identity deletion**. The check is owner-only and audited once when ready; it does not delete the identity. It blocks while the current individual quota day or month has an associated discovery, or while any execution remains active. This delay prevents the same identity from being recreated with a new UUID and immediately resetting the active individual quota. Historical administrator actors require separate review because audit actor foreign keys still reference Auth. The owner cannot prepare their own identity with this control.

When readiness is confirmed, an owner separately authorized to delete the real account can use the supported Supabase Auth user-management procedure. Do not delete any real account as part of implementation or testing. A database guard rechecks readiness and quota periods when the Auth link is removed; the beta tombstone and usage ledger remain, and audit subject references become null. The app does not hold a Supabase service-role Auth key or call the deletion endpoint. If the external operation fails or its result is uncertain, do not report deletion as complete; check the Auth provider and retry only through the approved procedure. The readiness check can report that the linked identity is absent, but it does not verify external backups, provider data or all related data.

Supabase documents that deleting an Auth user revokes refresh sessions but already issued access tokens can remain valid until expiry, and that Storage object ownership can block deletion. This application verifies identity server-side and retains the revoked tombstone. The Auth deletion boundary was tested with real Supabase Auth in an isolated local container and synthetic users; hosted Supabase permissions, Storage ownership, backups, recovery and OAuth remain unverified. See [Supabase user management](https://supabase.com/docs/guides/auth/managing-user-data). No hosted identity was deleted in testing.

## Feedback retention

After the provisional policy has been approved for the actual deployment, the owner can explicitly run the separate **Feedback retention** control. Each operation removes at most 100 feedback events older than 90 days and their current-evaluation and investigation links; it retains the discovery ledger and investigation text. It skips discovery rows locked by concurrent activity. A result of zero does not prove that no expired events exist while rows are locked; check again later. There is no scheduled cleanup. Discovery usage, audit, identities and provider data still need approved retention mechanisms.

## Export boundaries

The owner export supplies paginated selected account, discovery, feedback, recommendation and attempt metadata. The user can download the browser-local workspace separately. Neither export includes Supabase Auth/provider-held information, backups or data held by external research providers. Verify identity and authorization before providing exports, and use an approved secure delivery and disposal process. No complete provider export workflow is implemented.
