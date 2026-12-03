# Controlled beta feedback acceptance

The checks below use synthetic data, simulated providers and disposable PostgreSQL. The packaged HTTP test uses certificate-verified TLS to the database. They do not establish hosted provider configuration or release approval.

| Requirement | Local evidence |
|---|---|
| Ownership and fabricated identifiers | Packaged HTTP integration rejects another user's feedback and fabricated discovery and recommendation IDs. `test_feedback_ownership_and_current_values` and `test_feedback_validation_and_denominator_deltas` exercise ownership against PostgreSQL. |
| Idempotency and history | Packaged integration verifies a duplicate returns the original event, a conflicting reuse is rejected, and rejected submissions add no events. PostgreSQL verifies distinct updates remain in history while one current evaluation is counted. |
| Structured values and comments | PostgreSQL verifies invalid reasons, wrong recommendation scope and out-of-range ratings are rejected; a 500-character comment is accepted and a 501-character comment rejected. The packaged endpoint also rejects an oversized comment. |
| Denominators | `test_feedback_validation_and_denominator_deltas` compares before/after aggregates for all five dimensions across two completed discoveries, including a changed response and duplicate retry. Eligible, response and missing counts change independently as expected. Voluntary feedback is not a measure of overall satisfaction. |
| Signals, case review and evolution decisions | Packaged integration verifies linked observations and case separation, rejects unvalidated approval and unauthorized review, and requires complete experiment details and human validation before approving a versioned evolution record. |

Feedback comments and project content are not included in case-observation responses. Owner review remains necessary; a signal is not itself a confirmed defect.
