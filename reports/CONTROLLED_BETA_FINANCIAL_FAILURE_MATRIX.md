# Controlled beta financial failure verification

This is local verification with synthetic identities, disposable PostgreSQL and simulated provider adapters. It is not a monetary cap, invoice reconciliation, hosted-provider verification or financial acceptance. Public paid discovery remains disabled.

| Scenario | Evidence | Expected provider execution |
|---|---|---|
| Invalid project, language, identity, idempotency key or digest configuration | `test_pre_execution_rejections_make_no_paid_calls` | Zero calls. |
| Identity, reconciliation, admission, reservation, claim or first-stage storage outage | Same test | Zero calls; no in-memory fallback. |
| Waiting, suspended or revoked admission | Same test; admission and identity suites | Zero calls. |
| Disabled, shutdown, exhausted quota, active request, duplicate or conflicting idempotency | Same test and PostgreSQL reservation suite; packaged HTTP/TLS checks independently exercise shutdown and individual daily exhaustion, including no reservation | Zero calls for a rejected new execution. |
| Invalid, rejected or unavailable clarification continuation | Same test; PostgreSQL clarification suite | Zero calls for that continuation. |
| Denied or unavailable planning allowance | Same test | Zero calls. |
| Denied or unavailable search or assessment allowance after earlier work | `test_later_stage_rejection_makes_no_further_paid_calls`; PostgreSQL shutdown test | No call to the denied stage or later stage. Prior calls may already have incurred charges. |
| Individual daily/monthly and global daily/monthly limits | `test_quota_day_and_month_attribution`, `test_global_daily_and_monthly_boundaries`; reservation concurrency test | Rejected reservation does not acquire a provider allowance. |
| Concurrent reservation and duplicate/conflicting idempotency | `test_concurrent_admission_reservation_and_permissions` | Only an authorized reservation can advance. |
| Interrupted or expired execution, locked reconciliation | `test_timezone_and_expired_lease`, `test_reconciliation_skips_locked_discovery_and_preserves_usage` | Uncertain prior usage is retained; no automatic refund. |
| Provider timeout after the planning request starts | `test_provider_timeout_stops_later_calls_and_marks_failure` | The attempted provider call may have incurred charges; no search follows. |
| Accounting write rejected after a model response | `test_usage_write_rejection_stops_subsequent_provider_calls` | The model call has already occurred; subsequent provider calls stop. |
| Missing or unverified session, origin and owner isolation | `test_beta_http.py`, `test_beta_identity.py`, packaged HTTP/TLS integration | Rejected pre-execution requests do not reach paid adapters. |

The phrase “every rejected request makes zero paid calls” cannot be true of a request rejected after a paid planning or search call has already started or completed. The enforceable distinction is zero calls for pre-execution rejection, and no further calls after a later denial. Interrupted or uncertain provider consumption remains counted. This matrix does not assert that provider calls are free, reversible, or that manual billing observations are independently verified invoices. Complete hosted authentication and all integrated quota/clarification combinations remain tracked separately in the acceptance matrix.
