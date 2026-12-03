# Controlled beta acceptance matrix

This matrix is a working audit against `docs/CONTROLLED_PUBLIC_BETA_CONTRACT.md`, especially sections 16–24. **Satisfied** means the specified behavior has implementation and relevant local evidence, not release approval. **Failed** means incomplete, unverified as an integrated acceptance criterion, or known not to meet the requirement; it does not necessarily mean a test failed. **Externally blocked** means that specific item requires actual owner/provider configuration, authorization, terms or an external environment. A row is not closed by a mock of an external service. Earlier checkpoint entries are historical; this matrix records current gaps.

## Investigation and Evolution Memory

| Requirement | Status | Evidence or exact remaining work |
|---|---|---|
| Deterministic feedback signals: insufficient evidence, relevance, implemented, feasibility, cost, complexity, insufficient novelty | Satisfied | Migrations 006–007; `test_beta_postgres.py`; observations are individually linked. |
| Missing search-provider publication date signal | Satisfied | Migration 030; packaged HTTP/TLS integration. Availability is not proof of novelty or development date. |
| Quotation matching failure signal | Satisfied | Migration 031; offline workflow and packaged HTTP/TLS integration verify a rejected quote produces a count, does not expose quote text and loses its link on account erasure. Matching does not establish source truth. |
| Inconsistent source metadata signal | Satisfied | Migration 032 compares usable publication dates for the same URL within one execution, retaining only a count and discovery link. Offline matching/nonmatching tests and packaged HTTP/TLS observation checks passed; no source truth is asserted. |
| Repeated recommendation references | Satisfied | Migration 032 records a count when at least two eligible candidates reference the same source within one discovery. Offline negative/positive and packaged HTTP/TLS checks passed. No URL, recommendation text or cross-discovery fingerprint is retained. |
| Repeated insufficient-novelty observations | Satisfied | Each explicit structured report links to its deduplicated case, with feedback count visible; no statistical threshold is claimed. See `docs/CONTROLLED_BETA_INVESTIGATION_WORKFLOW.md`. |
| Category concentration where available | Satisfied | No sufficiently narrow safe category is currently retained; the investigation workflow documents why concentration cannot be inferred. No concentration defect is claimed. |
| Fewer than three recommendations not automatically defective; no unsupported missing-information claim | Satisfied | `test_beta_workflow.py` exercises zero, one and two supported recommendations without a count signal or missing-information notice; disposable PostgreSQL verifies completion and no investigation case at each count. |
| Case states, observation/evidence/hypothesis/conclusion distinction and owner review | Satisfied | Migrations 006, 015, 018, 027, 030; packaged HTTP/TLS owner review and observation checks. Human review remains necessary to establish a defect. |
| Deduplication without losing observations | Satisfied | Feedback deduplication remains covered; disposable PostgreSQL concurrently creates quotation, source-date, metadata and repeated-reference signals and verifies one case with two observations each. Packaged erasure tests remove the respective account links without removing other observations. |
| Evidence and hypothesis separation; no autonomous search/model/behavior changes | Satisfied | Packaged HTTP/TLS verification observes feedback, quotation, source-date, metadata and repetition cases as open, unvalidated observations with no hypothesis; only explicit owner review records a hypothesis or validated conclusion. No investigation workflow invokes providers or changes engine behavior. |
| Evolution record linkage, draft versions, human decision, baseline/candidate/criteria/outcome/rollback | Satisfied | Migrations 016–018; packaged HTTP/TLS tests cover review before approval, edits and stale decisions. |
| Organize related cases and patterns by engine version | Satisfied | Migration 033 provides version-checked owner grouping of up to 20 related cases, displaying each engine version and review state. Packaged HTTP/TLS tests cover grouping, authorization, stale updates and locked approved records. |
| Separate raw feedback, signals, findings, proposals, experiments and approved knowledge | Satisfied | Packaged flow verifies positive feedback creates no case or evolution record, signals remain observations, and a linked draft requires human validation and complete experiment details before approval. Related cases remain separately identifiable. |
| Stable baseline, review cadence, release/rollback guidance without autonomous learning | Satisfied | Owner workflow documents cadence, stable baseline, controlled evaluation and release/rollback; packaged cross-signal case review and versioned record tests enforce human approval and required baseline, candidate, outcome and rollback fields. |

## Privacy, export, deletion and retention

| Requirement | Status | Evidence or exact remaining work |
|---|---|---|
| No default private project/prompt/query/source-content retention | Satisfied | Packaged HTTP/TLS integration sends synthetic canaries in the project, generated query, source excerpt and recommendation while triggering all four evidence/repetition signals, then scans every application-private table and captured application output. No canary or fixture session token is retained or logged. This covers the application path, not provider or hosting logs; pseudonymous metadata remains personal data. |
| Feedback cleanup over 90 days | Satisfied | Manual bounded owner operation; migration 022 and packaged integration. It is not scheduled and may skip locked rows. |
| Deterministic bounded usage/accounting retention | Failed | No approved owner-operated cleanup policy or implementation for expired usage, audit and remaining investigation records. Preserve active quota and justified accounting obligations. |
| Application account erasure and active quota preservation | Failed | Migrations 024–025 erase selected data, preserve quota ledger and gate Auth detachment; residual case/evolution text and retention remain unresolved. |
| Complete application account export | Failed | Account, discovery, feedback, recommendation, attempt, investigation-signal and browser-local workspace exports exist; migration 035 adds subject-specific administration metadata and erasure timestamps. Shared case text, actor identities, detached audit subjects and security metadata remain excluded pending owner/legal review of request-specific access and justified omissions. |
| Provider/Auth export and deletion procedure | Externally blocked | Actual provider account configuration, attribution, retention, backups and authorized request processes must be verified; local procedure is in `docs/CONTROLLED_BETA_PRIVACY_OPERATIONS.md`. |
| Genuine Supabase Auth deletion | Externally blocked | Local real Auth container integration passed at `dfa165a`; hosted grants, Storage, backups and environment require authorized external validation. |
| Re-identification, owner review and secure export handling | Failed | Complete acceptance tests and approved operational procedure for identity, delivery, case text, restoration and residual records. |
| Public-query sensitive-data protection | Failed | Recognizable-pattern preflight at `741858c` is not comprehensive. Implement or obtain an approved adequate workflow before release; provider terms verification is separately external. |
| Explicit user authorization for future private investigation snapshots | Satisfied | No private snapshot ingestion was added; contract specifies this as a later extension. |

## Bilingual interface and legal

| Requirement | Status | Evidence or exact remaining work |
|---|---|---|
| English/French legal drafts reflecting actual flows | Failed | Drafts now describe the expanded account export and its current omissions in both languages; complete end-to-end reconciliation with all flows and required disclosures remains. |
| Legal approval, controller/contact, bases, transfers and publication | Externally blocked | Owner/legal decisions and provider contracts are missing; drafts are not approved or publishable. |
| Public packaged legal page with safe approval gating | Satisfied | `/legal` and `/api/legal` are in the allowlisted package. The API returns content only with the explicit approval flag and all three bounded EN/FR sections; otherwise the page displays an unavailable notice. `test_legal_publication.py` covers missing, malformed, incomplete and approved configurations, language switching and text-only rendering. Packaged HTTP/TLS tests verify registration cannot be opened without complete configuration and that withdrawal blocks new queue entries while existing admitted users can return. Migration 036 gates all server admission paths. Actual content approval and publication remain external. |
| Complete English/French user and owner interfaces | Failed | Selected French browser paths passed; inventory all controls, dynamic server values, errors and legal navigation; implement missing translations and test both languages. |
| Language behavior and original quotations preserved | Failed | Selected prompt/quotation checks exist; full packaged language-switching and untranslated-source acceptance remains. |

## Financial controls

| Requirement | Status | Evidence or exact remaining work |
|---|---|---|
| Atomic individual/global reservations, idempotency, stage allowances and shutdown | Satisfied | PostgreSQL lifecycle suite and packaged flow; stages authorized before provider execution, with shutdown rechecked. |
| Uncertain/interrupted usage and lock-safe reconciliation | Satisfied | Migrations 005 and 029; local PostgreSQL tests. Busy or backlogged rows require later passes; no automatic refund. |
| Response-reported model usage and owner-entered account billing observations | Satisfied | Migrations 010, 026, 028; packaged tests. Missing data, account totals and quota months are explicitly distinguished. |
| Reliable monetary reservation and strict cap where defensible | Externally blocked | Requires binding account-specific pricing and complete charge bounds, including provider behavior and terms. Request limits are not a monetary cap. |
| Automatic provider-invoice reconciliation and Tavily actual consumption | Externally blocked | Requires approved account access, billing data and attribution/period semantics. Do not equate manual observations with independently verified invoices. |
| Dedicated credentials, owner financial acceptance and provider settings | Externally blocked | Must be configured and verified in authorized external environment; paid discovery remains disabled. |
| Financial abuse/failure matrix including every rejected request making zero paid calls | Failed | `CONTROLLED_BETA_FINANCIAL_FAILURE_MATRIX.md` maps pre-execution rejections and storage failures to zero-call tests and records that a later denial stops subsequent calls. A literal zero-call claim for an execution rejected after a provider call is impossible; the already-attempted call may incur charges. Keep this row open until the acceptance wording is reconciled with failure accounting and the full integrated scenario matrix is verified. |

## Integrated acceptance and release gates

| Requirement | Status | Evidence or exact remaining work |
|---|---|---|
| Authentication, admission, forged/expired sessions, OAuth callback, capacity and owner isolation | Satisfied | `CONTROLLED_BETA_AUTH_ACCEPTANCE.md` maps the complete local matrix. Real disposable Supabase Auth accepts a valid session and rejects forged/expired tokens; packaged and PostgreSQL tests cover callback manipulation, verified identity, admission, capacity and owner isolation. Hosted Google OAuth, role grants and production configuration remain separately externally blocked. |
| All quota boundaries, concurrency, clarification, rollover/DST, store outage, timeout, shutdown and zero calls on rejection | Failed | The disposable PostgreSQL suite now verifies individual and global daily/monthly boundaries; workflow tests cover pre-execution storage outages and timeouts with conservative prior-call accounting. Complete the remaining end-to-end clarification, rollover and failure combinations; distinguish pre-execution rejections from failures after a provider call. |
| Feedback ownership, fabricated IDs, idempotency, comments, denominators and case/evolution approval | Satisfied | `CONTROLLED_BETA_FEEDBACK_ACCEPTANCE.md` maps packaged HTTP/TLS and disposable PostgreSQL evidence. Tests cover ownership, fabricated IDs, duplicate and conflicting requests, 500/501-character boundaries, all five denominator deltas, signal observations and human-gated evolution approval. |
| Cross-user isolation, no sensitive logs/secrets, export safety, deletion, workspace switching and legacy migration | Failed | Selected packaged tests exist; complete cross-feature acceptance and inspect public bundle. JSON export exists; CSV formula-safety applies if CSV is introduced. |
| Public demo, full bilingual interface, evidence quotation, workspace, imports, pending state, reduced motion, responsive/accessibility | Failed | Selected browser checks exist; complete the contract's end-to-end matrix and address failures. |
| Package allowlist, TLS, CSP/redirects and production fail-closed configuration | Satisfied | `CONTROLLED_BETA_PACKAGE_ACCEPTANCE.md` maps checks against a fresh artifact: explicit allowlist and secret canaries, CSP and local rewrites, default and incomplete production configuration, OAuth redirect rejection, verified provider TLS and database `verify-full`. Provider TLS tests passed in a network-disconnected container; hosted TLS and pooler validation remain separately externally blocked. |
| Hosted identity, production TLS/pooler and provider settings | Externally blocked | Requires an authorized configured external test environment. No production migration or paid call is authorized. |
| Release approval | Externally blocked | Legal, provider, financial exposure and deployment approval remain explicit owner gates. Keep beta authentication and paid discovery disabled. |
