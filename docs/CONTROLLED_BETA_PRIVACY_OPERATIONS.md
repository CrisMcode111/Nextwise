# Controlled beta privacy operations — incomplete, not approved for production

This procedure describes the application functionality currently implemented. It is not approval to operate on production data, a complete erasure procedure, or a legal retention determination. Registration and paid discovery remain disabled pending the contract's release gates.

## Selected application-data erasure

The owner must first verify the requester and the exact immutable Supabase user UUID through an independently approved process. Preserve an export only when appropriate and authorized; exported files contain personal data. In the owner interface, enter that UUID in **Account application data erasure**, review the scope and confirm. Do not execute this action against a real account without the required authorization.

The first operation revokes the account and audits the request. A revoked account with an erasure request cannot be returned to the queue through normal administration and cannot submit feedback. If a discovery is reserved, running or awaiting clarification, the operation returns `pending_execution`; wait for it to finish or for the existing expiry reconciliation to run, then retry. Revocation cannot cancel an already incurred provider charge. Do not force a refund or erase uncertain consumption.

Each subsequent operation removes up to 100 feedback events, their current-evaluation entries and their investigation links, recording the count in the audit. Repeat after a `more` result. When no feedback remains, the operation removes recommendation metadata and replaces the stored project digest and discovery idempotency keys, then records completion. A repeated completed request is a no-op. Revocation, removal and their audit records are transactional per operation.

**Remaining data:** the Supabase Auth identity, beta user UUID, discovery and attempt records, provider-usage reports, usage counts, dates, cost metadata and audit records remain. Investigation and evolution text may contain information requiring case-by-case review; removing links does not automatically erase that text. Browser-local projects and downloaded files are outside this operation. Backups and provider-held data require separate review. These records are potentially personal data. A justified basis, scope, retention duration, Auth identity deletion strategy compatible with foreign keys, and provider procedures are not yet established. Do not represent the result as complete account deletion or anonymization.

## Feedback retention

After the provisional policy has been approved for the actual deployment, the owner can explicitly run the separate **Feedback retention** control. Each operation removes at most 100 feedback events older than 90 days and their current-evaluation and investigation links; it retains the discovery ledger and investigation text. It skips discovery rows locked by concurrent activity. A result of zero does not prove that no expired events exist while rows are locked; check again later. There is no scheduled cleanup. Discovery usage, audit, identities and provider data still need approved retention mechanisms.

## Export boundaries

The owner export supplies paginated selected account, discovery, feedback, recommendation and attempt metadata. The user can download the browser-local workspace separately. Neither export includes Supabase Auth/provider-held information, backups or data held by external research providers. Verify identity and authorization before providing exports, and use an approved secure delivery and disposal process. No complete provider export workflow is implemented.
