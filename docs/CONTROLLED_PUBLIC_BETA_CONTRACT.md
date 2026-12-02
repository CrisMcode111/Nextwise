# WhatNext Lens by OriaLabs
## Controlled Public Beta — Final MVP Implementation Contract

### 1. Mission

Prepare the validated WhatNext Lens MVP for a secure, bilingual, financially controlled public beta.

Deliver a complete, integrated implementation supporting public product discovery, automatic beta admission, protected AI research, persistent quota enforcement, structured feedback and evidence-based evolution foundations.

The product must remain simple for visitors, inexpensive to operate and manageable by a single owner.

The objective is a usable beta product, not a demonstration of disconnected components.

Do not redesign the validated discovery engine or expand this task into a full SaaS platform.

### 2. Authoritative baseline

Repository: `CrisMcode111/Nextwise`

Validated baseline:
- Branch: `fix/research-plan-contract`
- Commit: `e507f1d94b9a0434541a560749bf7ab7d6e46942`

The baseline has successfully completed live discovery for AI Raw Gourmet and Mademoiselle Truffe.

Inspect the repository and current worktree before modifying anything.

Create an isolated release-preparation branch from the validated baseline.

Inspect actual contracts and dependencies, particularly:

- `deploy/vercel_demo/online.py`
- `deploy/vercel_demo/online_api.py`
- `deploy/vercel_demo/online.html`
- `deploy/vercel_demo/online.js`
- `deploy/vercel_demo/style.css`
- `scripts/build_online_mvp.py`
- Existing public packaging, browser, API and TLS tests.

Preserve existing branches, tags, deployments and unrelated work.

Do not modify the separate local Nextwise runtime, Zetaris, H-MEM or Meterless integrations.

### 3. Non-negotiable preservation requirements

Preserve:

- Current AI model and validated provider transport.
- Certificate verification.
- Research planning and structured-output contracts.
- Deterministic validation and evidence provenance.
- Existing provider timeouts and bounded requests.
- Maximum three recommendations.
- Original source quotations.
- Compact recommendation cards and expandable analysis.
- Project understanding and clarification capabilities.
- Discovery timestamps.
- PDF/TXT extraction.
- Public GitHub repository ingestion.
- Browser-local project memory.
- Project separation.
- Remember, Explore, Dismiss and Undo.
- Notes and progress.
- Existing brand, hero and visual identity.

Do not add provider calls to ordinary discovery, except as explicitly permitted by the bounded clarification contract below.

Do not weaken existing validation to accommodate new functionality.

Do not introduce fabricated recommendations, supporting evidence or research progress.

### 4. Selected technical architecture

Use:

- Existing Vercel static frontend and Python serverless API.
- Supabase Auth for managed authentication.
- Supabase PostgreSQL for persistent beta, quota and feedback data.
- Supabase-supported Google OAuth with PKCE as the initial public authentication method.
- Existing OpenAI and Tavily integrations.
- Existing browser-local project workspace.

Do not introduce Redis in addition to PostgreSQL.

Do not introduce a second application framework, separate backend service, custom authentication server or background worker unless a verified incompatibility makes the selected architecture impossible.

Before implementation, verify current official documentation for:

- Supabase Auth OAuth configuration and verified identity behavior.
- Supported PKCE exchange and session management.
- Database access and transaction mechanisms.
- RLS, RPC and database function permissions.
- Free-tier conditions and data-region availability.
- Google OAuth production/test-user restrictions.
- Vercel compatibility and deployment requirements.

Known constraints:

- Supabase's default email delivery service is restricted and cannot support unrestricted public email registration.
- Do not depend on default SMTP for beta onboarding.
- Google OAuth is the proposed initial method to avoid custom SMTP infrastructure.
- Google OAuth configuration may require owner participation and publishing or verification steps.
- Supabase Free has operational limitations, including inactivity pausing and lack of automatic backups.
- Vercel Hobby is restricted to personal, non-commercial use. A free public beta is not automatically eligible.

Do not silently substitute another architecture.

If a selected service has a genuine incompatibility, identify the precise contract, provide a minimal alternative and stop only the affected integration.

No paid services, subscriptions, upgrades, account creation or production activation without explicit owner approval.

### 5. Public product experience

Expose a public product landing page without requiring authentication.

Include:

- Existing brand and hero Intelligence Field.
- Clear product positioning.
- Explore Demo.
- Join the Beta.
- Sign In or Continue to Workspace.
- English/French language selector.

The public demonstration must use an explicitly labeled synthetic or approved static dataset.

It must demonstrate project understanding, recommendation cards, expandable analysis and opportunity decisions without external research.

Never silently publish existing private AI Raw Gourmet or Mademoiselle Truffe project descriptions.

Demo state must be isolated from authenticated workspace state and production feedback statistics.

Demo interaction must generate zero OpenAI and Tavily calls.

### 6. Authentication and automatic beta admission

Visitors authenticate through the configured managed Google OAuth flow.

After successful authentication:

1. Validate identity server-side through the trusted authentication provider.
2. Require an authenticated, verified email identity.
3. Identify the user using the immutable provider-backed Supabase user UUID.
4. Execute automatic admission transactionally.
5. Admit immediately if registration is open and capacity is available.
6. Otherwise assign waiting status.
7. Display the current admission status and appropriate next action.

Provisional beta defaults:

- Maximum admitted population: 5.
- Registration initially closed until externally configured and explicitly enabled by the owner.
- No manual approval required for ordinary admission.
- No automatic invitation emails or outbound marketing emails.
- Waiting users may check their status after authentication.
- Waiting users can obtain admission automatically when capacity becomes available, following a documented deterministic queue policy.

Prevent duplicate admission for the same verified identity.

Implement secure session refresh, expiration and logout using documented supported mechanisms.

Avoid relying on paid-only session-control features.

Use standard secure authentication libraries or documented managed-auth endpoints, not custom cryptographic authentication.

Protect against OAuth callback tampering, untrusted redirects and account confusion.

Use an explicit redirect allowlist for authorized Preview and production addresses.

Do not place access tokens in persistent browser workspace records, URL query strings, analytics or logs.

Prefer secure HttpOnly session cookies through the server-mediated authentication flow where supported. Apply appropriate Secure, SameSite and CSRF controls.

Validate the authentication design against Supabase's actual supported PKCE and token-refresh contracts before implementation.

The owner identity must be explicitly configured using an immutable authenticated user identifier.

No self-assigned admin role, client-provided admin claim or email-suffix authorization.

Preserve the previous shared access code only if necessary for an explicitly isolated protected development mode. It must not bypass beta admission, quota or financial protection in production.

### 7. Data model

Create version-controlled, non-destructive PostgreSQL migrations.

Use a minimal relational model with actual foreign keys, unique constraints, timestamps, state constraints and appropriate indexes.

The following logical entities are required. Naming may follow existing conventions, but their semantics must be preserved.

**beta_settings**

Singleton configuration containing:

- Registration enabled.
- Discovery enabled.
- Maximum admitted users.
- Daily individual discovery limit.
- Monthly individual discovery limit.
- Global daily limit.
- Global monthly limit.
- Quota timezone.
- Financial budget configuration where reliable cost bounds are available.
- Configuration version and modification timestamp.

**beta_users**

- Auth user UUID.
- Admission status: waiting, admitted, suspended or revoked.
- Queue/admission timestamps.
- Access state modification timestamp.

Avoid unnecessary duplication of email addresses.

**discoveries**

- Server-generated discovery UUID.
- Authenticated owner UUID.
- Idempotency reference.
- Original quota day and month.
- Engine version.
- Language.
- Lifecycle state.
- Created and completed timestamps.
- Aggregate provider-call counters.
- Usage accounting status.
- Confirmed and estimated cost metadata, distinguished explicitly.
- Non-sensitive diagnostic reason codes.

**discovery_attempts**

- Parent discovery reference.
- Attempt identifier.
- Attempt sequence.
- Reserved provider-call allowances.
- Execution ownership and lease state.
- Provider usage metadata.
- Terminal accounting status.

**recommendation_refs**

- Server-generated recommendation UUID.
- Parent discovery UUID.
- Minimal permitted evaluation metadata.
- Public evidence references only where safe to retain.
- Novelty classification.
- Provenance-check outcomes.

Do not store complete private recommendations by default.

**feedback_events**

- Server-generated event UUID.
- Discovery reference.
- Optional recommendation reference.
- Authenticated user reference.
- Event type.
- Validated structured evaluation.
- Optional bounded feedback comment.
- Timestamp.
- Engine version obtained server-side.
- Idempotency reference.

**investigation_cases**

- Case UUID.
- Investigator category.
- Trigger.
- Evidence and feedback references.
- Engine version.
- Observation.
- Hypothesis.
- Review status.
- Resolution.
- Human-validation status.

**evolution_records**

- Record UUID.
- Related investigation references.
- Record type.
- Generalized finding.
- Supporting evidence references.
- Affected component.
- Baseline version.
- Candidate version.
- Evaluation criteria.
- Experiment outcome.
- Approval state.
- Rollback reference.

Include a minimal administrative audit record for access revocations, settings changes and shutdown actions.

Do not use unstructured JSON as a substitute for core ownership, lifecycle or quota constraints.

Do not create a vector database, server-side project document store or additional learning infrastructure.

### 8. Database security and transaction contracts

The server is the authority for identity, ownership, admission, usage, recommendation references and engine version.

Enable appropriate RLS and deny unintended anon/authenticated access to private application tables.

Only expose explicitly required operations.

Prefer server-only database access for privileged quota and administrative operations.

Do not expose a service-role key, secret key or database credentials to the browser.

If public project URL or publishable authentication key is required, distinguish it clearly from privileged credentials.

Use narrow transactional database functions for atomic operations.

Explicitly verify:

- Function execution privileges.
- Schema permissions.
- Fixed search paths and qualified object references.
- Absence of unintended PUBLIC grants.
- Cross-user isolation.
- SQL parameterization.
- Transaction behavior under concurrency.

Do not assume RLS protects operations performed with privileged server credentials.

Perform authorization explicitly before privileged operations.

Database migrations must preserve existing records and must not run against production without owner authorization.

### 9. Atomic admission and quota enforcement

Provisional defaults:

- One logical discovery per user per calendar day.
- Ten logical discoveries per user per calendar month.
- Maximum five logical discoveries globally per day.
- Maximum fifty globally per month.
- One active logical discovery per user.
- Europe/Paris quota timezone.

All limits are owner-configurable.

Calculate quota periods server-side using the authoritative database clock and configured timezone.

Handle daylight-saving changes, month boundaries and concurrent requests.

Use one transactional reservation operation that:

1. Validates current user admission.
2. Checks registration-independent discovery availability.
3. Checks emergency shutdown.
4. Checks existing idempotency records.
5. Checks active execution state.
6. Checks individual daily and monthly allowances.
7. Checks global daily and monthly allowances.
8. Reserves the logical discovery and bounded attempt allowance.
9. Returns authoritative reservation and execution information.

Use database-level locking or an equivalent proven atomic strategy.

Do not separate read/check/increment into independently committed operations.

Authenticate and validate non-billable input before reservation where possible.

Before invoking any paid provider, require a valid reserved execution allowance.

Treat the quota ledger as the source of truth.

If authentication, storage or reservation fails, make zero billable provider calls.

Do not use browser storage or serverless process memory for authoritative quotas.

### 10. Discovery lifecycle, idempotency and clarification

Use explicit lifecycle states, including:

- Reserved.
- Running.
- Awaiting clarification.
- Completed.
- Failed.
- Interrupted or consumption uncertain.

The same idempotency reference must not initiate duplicate paid execution.

Bind idempotency records to the authenticated user and relevant immutable request identity.

A duplicate request must return the existing execution status or a documented safe response.

Do not implement automatic paid replay when a response was lost.

Do not centrally retain complete project content solely to reconstruct a lost response.

Document the resulting recovery limitation.

#### Bounded clarification policy

One logical discovery may include:

- One initial planning call.
- At most one user-initiated clarification continuation.
- At most one additional planning call for that continuation.
- At most one ranking/assessment call.
- At most three Tavily Basic searches in total.

A clarification-only planning result must not execute Tavily or ranking calls.

The continuation must:

- Reference the original authenticated discovery UUID.
- Belong to the same user.
- Occur only while awaiting clarification.
- Use a single-use continuation allowance.
- Remain within the reserved discovery and financial allowance.
- Be subject to a bounded expiry, provisionally 30 minutes.
- Preserve the original quota attribution even across day/month boundaries.

Bind the original project to the continuation using a short-lived server-side digest or equivalent mechanism rather than retaining complete project text.

Transmit clarification answers as explicit bounded contextual fields.

Do not allow the user to substitute an unrelated project.

If a second clarification-only result occurs, terminate safely with a clear explanation.

No unlimited continuation or hidden retries.

Preserve the existing ordinary discovery path and its existing provider-call budget.

Document the increased maximum exposure of the clarification-enabled path and include it in financial reservations.

#### Failure accounting

Release reservations only when it is demonstrable that no billable provider execution occurred.

Once provider execution begins, or consumption becomes uncertain, do not automatically restore the logical discovery allowance.

A serverless timeout or expired execution lease must not silently refund usage.

Use conservative reconciliation for interrupted operations.

Ensure multiple concurrent functions cannot acquire the same execution allowance.

The owner may investigate exceptional cases, but quota corrections must be traceable and must not erase confirmed consumption.

### 11. Financial safeguards

Inspect the current actual engine, request limits, response limits, provider calls and timeout behavior.

Verify current official model pricing and Tavily pricing before presenting cost estimates.

Do not rely on previous informal cost estimates.

Use:

- Dedicated application provider credentials where supported.
- Existing strict request-size and output-token limits.
- Atomic individual and global usage reservations.
- Provider-call limits enforced server-side.
- Emergency shutdown.
- Usage reconciliation.
- Explicit accounting for uncertain provider consumption.

Where a defensible monetary upper bound can be established, reserve it transactionally before execution and reconcile against reliable usage metadata.

Use integer monetary units, such as micro-USD, rather than floating-point accounting.

If a provider charge cannot be bounded reliably, distinguish clearly:

- Enforced request quotas.
- Conservative estimated exposure.
- Reported provider consumption.
- Actual confirmed billing.

Do not falsely label request quotas, budget alerts or cost estimates as an absolute monetary billing cap.

If a strict owner-configured monetary cap cannot be enforced with the available price and usage contracts, report that limitation.

Keep public paid discovery disabled until the owner explicitly accepts the defined financial exposure and configures the relevant limits.

Check emergency shutdown before each external provider stage where practical.

Explain that a shutdown cannot cancel already incurred charges.

No new paid provider calls during implementation or offline verification.

### 12. Public endpoint abuse protection

Protect all authenticated endpoints, not only discovery.

Apply appropriate bounded input sizes, rate limits and authorization to:

- Authentication initiation.
- Admission checks.
- GitHub ingestion.
- Discovery status.
- Feedback submissions.
- Administrative actions.
- Data exports.

Preserve existing public GitHub URL and ingestion safety constraints.

Do not implement arbitrary website ingestion.

Prevent repeated non-billable operations from becoming unbounded infrastructure consumption.

Use provider-supported OAuth and authentication rate-limiting mechanisms where available.

Do not claim verified email eliminates multi-account abuse. Global limits remain authoritative.

### 13. English/French localization

Implement maintainable centralized EN/FR translation resources.

Include:

- Static labels.
- Dynamic workspace messages.
- Authentication.
- Admission and waiting status.
- Quota availability.
- Errors.
- Feedback.
- Administration.
- Privacy notices.
- Terms and beta information.
- Accessible descriptions and status announcements.

Select the initial language from browser preferences with English fallback.

Persist the preference locally and update the document language attribute.

Use locale-aware dates and time formatting.

Add a bounded API language field supporting only `en` or `fr`.

Preserve compatibility with older request payloads where safe.

Use the selected language for:

- Project understanding.
- Clarification questions.
- Recommendation explanations.
- Feasibility assessments.
- Uncertainty.
- Next actions.

Do not translate internal enums, database identifiers, JSON keys, exact source quotations or source URLs.

Keep search planning language independent of the interface language when necessary to find stronger international sources.

Do not restrict research to French-language sources merely because French is selected.

Existing saved recommendation content remains in its generation language.

Changing language must not trigger a paid call or automatic translation.

Use simulated providers to verify both output-language contracts.

### 14. Workspace identity and privacy isolation

Preserve browser-local project storage.

Prevent accidental cross-account exposure on a shared browser.

Namespace authenticated workspaces by immutable user identity.

Isolate public demo storage.

Do not display another user's workspace after logout.

Preserve existing local workspace records without assigning them silently to a newly authenticated account.

Provide an explicit one-time local migration or import decision for pre-beta legacy workspace data.

Test account switching and storage failures.

Do not promise cross-device synchronization.

Explain that browser-local storage is not encrypted private cloud storage and may be accessible to someone with access to the same browser profile.

Provide a clear local workspace deletion action.

### 15. Discover activity visual refinement

Replace only the pending-discovery activity artwork.

Visual direction: Emerging Perspectives.

Create a geometrically coherent optical lens composed of fine translucent emerald and champagne-gold filaments.

Use a slow and restrained change of perspective and focusing motion.

Avoid:

- Atom-like orbital symbols.
- Worm-like paths.
- Generic spinners.
- Mechanical rotation.
- Excessive decoration.

Retain the existing hero Intelligence Field.

Use lightweight local Canvas, SVG or CSS.

Support reduced motion, accessibility and responsive sizing.

Start only when discovery is genuinely pending.

Stop rendering and release animation resources after every terminal outcome.

Preserve previous recommendations during discovery.

Indicate actual activity without invented progress percentages or research stages.

### 16. Feedback Intelligence

Implement optional, concise feedback.

At discovery level, capture independent dimensions:

- Overall usefulness.
- Relevance.
- Novelty to the user.
- Feasibility.
- Actionability.

Allow a skip option and avoid forcing evaluation of every dimension.

At recommendation level, allow structured reasons such as:

- Already known.
- Already implemented.
- Not relevant.
- Too expensive.
- Too complex.
- Insufficient evidence.
- Insufficient novelty.
- Valuable and worth exploring.

Optional feedback comments must be bounded and accompanied by a confidentiality reminder.

Where the applicable privacy basis and disclosure permit, collect minimal structured interaction events:

- Remember.
- Explore.
- Dismiss.
- Undo dismissal.
- Explicit implementation or progress feedback.

Do not collect private workspace notes.

Do not treat Remember, Explore or Dismiss as definitive effectiveness judgments.

Feedback events must reference actual server-registered discoveries and recommendations owned by the authenticated user.

Create recommendation references server-side before returning completed discovery results.

Never trust client-provided engine versions, ownership or arbitrary recommendation identifiers.

Handle duplicates idempotently.

Distinguish current evaluations from event history so repeated clicks do not inflate statistics.

Feedback failures must not destroy or invalidate a completed discovery.

Do not require a paid model call to submit or analyze ordinary feedback.

### 17. Evidence retention and privacy contract

Separate three memory layers:

**Project Memory**

Private project text, extracted documents, saved opportunities, notes and decisions remain in browser-local project storage.

The existing bounded discovery workflow may transmit necessary context to the AI provider.

**Experience Memory**

Store minimal structured product-performance information.

**Evolution Memory**

Store validated generalized findings about the research and evaluation system, not user projects.

Default server-side retention must exclude:

- Uploaded files.
- Complete project descriptions.
- Private repository material.
- Full prompts.
- Raw search query histories.
- Complete private recommendations.
- Private workspace notes.
- Authentication secrets.

Retain only evaluation-safe metadata necessary for investigation, such as:

- Engine version.
- Recommendation category where safe.
- Validated novelty classification.
- Evidence matching outcome.
- Source date availability.
- Provider-stage success/failure categories.
- Structured user feedback.
- Public source identifiers where confidentiality review permits.

Do not assume a source URL is harmless merely because it is publicly accessible.

If detailed investigation requires private context or snapshots, support explicit, purpose-specific user authorization as a later extension. Do not retain such content silently.

Document which investigations are impossible or inconclusive using minimal retained evidence.

Pseudonymous usage and feedback data remain potentially personal data.

Define a provisional retention policy, subject to owner approval before launch:

- Active account data while access is maintained.
- Usage and structured feedback retained for a bounded beta evaluation period, provisionally 90 days after collection.
- Generalized, genuinely non-identifying findings retained separately.
- Deletion or justified limited retention of data after account deletion.

Implement deterministic cleanup and owner-operable deletion/export procedures.

Do not introduce scheduled paid jobs.

Ensure deletion cannot be exploited to reset active quotas.

Do not describe pseudonymization as anonymization.

### 18. Investigation Layer — deterministic foundations

Prepare the future Evolution Intelligence architecture around four investigator roles:

1. Evidence Detective.
2. Relevance Detective.
3. Blind Spot Detective.
4. Evolution Detective.

Implement deterministic signal detection and a persistent investigation registry.

Do not implement autonomous AI investigators in this release.

#### Evidence Detective

Initial signals:

- Existing quotation-validation failures.
- Inconsistent source metadata.
- Missing dates relevant to novelty assessment.
- Explicit insufficient-evidence feedback.

Distinguish quotation matching from verification of source truth.

#### Relevance Detective

Initial signals:

- Explicit relevance concerns.
- Already-implemented reports.
- Feasibility concerns.
- Cost and complexity objections.

Do not assume an objection proves the recommendation is intrinsically invalid.

#### Blind Spot Detective

Initial signals:

- Repeated recommendation references.
- Repeated insufficient-novelty reports.
- Observable concentration in narrowly defined recommendation categories, where available.

Do not treat fewer than three recommendations as an automatic defect.

Do not claim missing information has been detected when no evidence supports that conclusion.

#### Evolution Detective

Initial responsibilities:

- Organize related investigation cases.
- Associate patterns with engine versions.
- Record proposed hypotheses for improvement.
- Support later controlled experiments.

Trigger cases from explicit structured signals or documented configurable recurrence thresholds.

Deduplicate related cases without erasing individual observations.

Each case must distinguish:

- Observation.
- Evidence.
- Hypothesis.
- Confirmed defect.
- Inconclusive finding.
- Human-validated conclusion.

Case states must include Open, Under Review, Confirmed, Rejected, Inconclusive and Resolved.

No external search, model calls or automatic behavioral changes.

### 19. Evolution Memory and future learning workflow

Implement a minimal versioned record structure and administrative workflow.

Preserve the distinction between:

1. Raw feedback.
2. Deterministic signals.
3. Investigated findings.
4. Proposed improvements.
5. Controlled experiments.
6. Approved generalized knowledge.

An evolution record must provide traceability to evidence, affected components, baseline and candidate versions, evaluation criteria and experiment outcomes.

Allow human review and approval.

Do not automatically convert positive feedback into system knowledge.

Do not inject raw user feedback into research prompts.

Do not implement self-modifying instructions, autonomous deployment or model training.

The eventual learning process should follow:

- Continuous collection.
- Weekly review.
- Immediate correction of reproducible defects.
- Pattern investigation when evidence accumulates.
- Controlled evaluation against a stable baseline.
- Human-approved integration.
- Versioned release and rollback.

The suggested 10–20 and 30–50 evaluated discovery milestones are operational review guidelines, not statistical proof thresholds.

This release must enable the future workflow without implementing its paid reasoning layer.

### 20. Private owner administration

Provide a minimal protected administrative interface.

Include:

- Beta capacity.
- Admitted, waiting, suspended and revoked access states.
- Registration open/closed control.
- Discovery emergency shutdown.
- Configurable individual and global quotas.
- Daily/monthly usage.
- Active and interrupted discoveries.
- Estimated versus confirmed usage/cost information.
- Structured feedback statistics.
- Evaluation sample sizes and missing-response counts.
- Investigation case list and review controls.
- Minimal evolution record management.
- Authorized CSV or JSON exports.
- Account data deletion/export procedures.
- Administrative change audit history.

Use deterministic aggregation.

Report denominators explicitly.

Do not infer overall user satisfaction from the subset of users who submitted feedback.

All operations require server-side owner authorization.

Prevent spreadsheet formula injection in CSV exports.

Never expose production secrets, tokens, private project documents or unrelated personal information.

### 21. Legal and transparency deliverables

Prepare bilingual draft pages:

- Privacy Policy / Politique de confidentialité.
- Terms of Use / Conditions d'utilisation.
- Beta Notice / Informations relatives à la bêta.

Base them on the actual implemented data flows.

Document:

- Data controller identity placeholders requiring owner completion.
- Authentication and storage providers.
- AI and search provider transmissions.
- Purpose and categories of data processing.
- Applicable lawful-basis considerations.
- Retention.
- User rights and contact route.
- Data export/deletion.
- Browser-local workspace behavior.
- Optional feedback and analytics.
- Relevant international transfer and subprocessor considerations.
- Limits of AI-generated recommendations.
- Beta availability and usage allowances.

Review current provider documentation and available data-processing terms.

Do not claim legal compliance has been certified.

Do not add blanket consent or a cookie banner for services not actually used.

Do not enable unnecessary tracking.

Public registration must remain disabled until essential legal information is approved and configured.

### 22. Packaging and deployment

Extend the actual isolated online MVP packaging contract.

Include every new required:

- Python module.
- Translation resource.
- Frontend asset.
- API route.
- Pinned dependency.
- Public legal page.

Maintain an explicit public-file allowlist.

Exclude from public artifacts:

- Database credentials.
- Environment files.
- Private runtime modules.
- Test fixtures containing sensitive content.
- Internal operational records.
- Administrative secrets.

Keep existing CSP protections.

Do not use unsafe-inline or unsafe-eval as shortcuts.

Update CSP narrowly when required by the verified authentication flow.

Preserve existing TLS and outbound network protections.

Provide version-controlled database migrations separately from public assets.

Do not modify existing production data or routing.

### 23. Implementation stages and mandatory checkpoints

Execute this task on one dedicated release-preparation branch.

Use independently testable stages, with documented verification after each stage.

**Stage A — Architecture and infrastructure contracts**

Deliver:

- Verified dependency compatibility.
- Data model and migrations.
- Auth integration contract.
- Transactional admission.
- Atomic quota reservation.
- Session and permission model.

Acceptance checkpoint:

- Real PostgreSQL transaction tests pass where a local test instance is available.
- Concurrent admission and reservation behavior verified.
- Database privilege boundaries checked.
- No provider calls.

Mocks alone are insufficient to establish transaction correctness.

**Stage B — Public product, onboarding and controlled discovery**

Deliver:

- Public landing.
- Static demo.
- Authentication flow.
- Automatic admission.
- Waiting state.
- Quota-aware discovery.
- Bounded clarification lifecycle.
- Workspace account isolation.
- Financial shutdown controls.

Acceptance checkpoint:

- Existing workspace and discovery regressions pass.
- Unauthorized and exhausted requests make zero billable calls.
- Concurrent and duplicate requests cannot exceed reservations.
- External authentication is either genuinely validated or explicitly marked pending configuration.

**Stage C — Feedback and Evolution Intelligence foundations**

Deliver:

- Structured feedback.
- Server-owned recommendation references.
- Investigation case registry.
- Deterministic triggers.
- Evolution records.
- Owner administration.

Acceptance checkpoint:

- Cross-user and fabricated-reference submissions rejected.
- Duplicate feedback does not inflate statistics.
- Privacy/data-minimization boundaries verified.
- Investigation findings clearly separated from hypotheses.
- No new LLM calls.

**Stage D — Localization, visual refinement and transparency**

Deliver:

- Full EN/FR interface.
- Language-aware discovery.
- Emerging Perspectives animation.
- Bilingual legal drafts.
- Local workspace privacy controls.

Acceptance checkpoint:

- Both languages verified across complete user flows.
- Evidence quotations unchanged.
- Reduced-motion and animation lifecycle verified.
- Desktop and mobile layouts reviewed.
- No paid translation calls.

**Stage E — Integrated release verification**

Deliver:

- Complete packaged artifact.
- Full integrated regression results.
- Deployment/configuration instructions.
- Rollback instructions.
- Protected Preview when justified and authorized.

Do not advance past a failed mandatory checkpoint for dependent functionality.

Correct reproducible failures within scope.

Continue unrelated independent tasks if an external provisioning blocker prevents verification of one integration.

Do not repeatedly ask the owner to approve routine engineering decisions.

### 24. Minimum acceptance test matrix

In addition to existing regressions, cover the following:

**Authentication and admission**

- Unauthenticated visitors can access the presentation and demo.
- Invalid, expired and forged sessions are rejected.
- Unverified identities cannot be admitted.
- OAuth callback manipulation and untrusted redirects rejected.
- Concurrent signups cannot exceed beta capacity.
- Existing admitted users can return.
- Waiting, suspended and revoked users cannot invoke discovery.
- Owner authorization cannot be self-assigned.

**Quotas and provider execution**

- Individual daily and monthly boundaries.
- Global daily and monthly boundaries.
- Concurrent reservation at the final available slot.
- Duplicate idempotency references.
- Same idempotency reference with incompatible request data.
- One active discovery per user.
- Day/month rollover and Europe/Paris DST.
- Initial clarification.
- Valid single continuation.
- Repeated, expired or cross-user continuation.
- Changed project during continuation.
- Failure before any provider call.
- Failure after possible provider consumption.
- Timeout and interrupted execution.
- Store outage.
- Emergency shutdown.
- Provider-call budgets.

Assert zero billable calls for every rejected request.

**Feedback and investigation**

- Discovery and recommendation ownership.
- Fabricated identifiers.
- Deduplication.
- Bounded comments.
- Structured feedback validation.
- Correct denominators.
- Investigation case triggers.
- Case deduplication.
- Evidence and hypothesis separation.
- Human approval requirements.

**Privacy and administration**

- No confidential project storage by default.
- No sensitive data in logs.
- No privileged secrets in public assets.
- Cross-user access rejected.
- Administrative authorization.
- CSV export safety.
- Data deletion/export.
- Active quota preservation after deletion requests.
- Workspace switching and legacy migration.

**Product experience**

- Non-billable public demo.
- Complete English/French interfaces.
- Correct language-selection behavior.
- Original evidence quotations preserved.
- Workspace lifecycle.
- Existing PDF/TXT and GitHub functionality.
- Pending animation lifecycle.
- Error and interruption cleanup.
- Reduced motion.
- Responsive layout.
- Accessibility.

**Packaging and transport**

- Actual packaged artifact tested, not only source files.
- Explicit package allowlist.
- Existing certificate-verified TLS tests.
- CSP and redirect verification.
- Production configuration fail-closed behavior.

Run real local PostgreSQL integration tests when technically available.

If unavailable, identify precisely which transaction/security gates remain unverified.

Do not report mocked external integrations as production-validated.

### 25. Resource and authorization boundaries

No paid OpenAI calls.

No paid Tavily calls.

No provisioning of paid services.

No account upgrades.

No production database migration.

No destructive changes.

No merge into main.

No production promotion.

No public domain rerouting.

No overwriting existing release tags.

No automatic researcher or investigator execution.

No speculative infrastructure expansion.

Do not disable existing security controls to facilitate testing.

Do not request or expose raw secret values through conversation, logs or source code.

Stop for a genuine authorization, infrastructure, security or financial blocker.

If configuration is missing, provide the exact owner action required, with environment variable names but never values.

### 26. Release acceptance and final report

A protected Preview may be prepared only after applicable offline tests pass and deployment authorization is available.

Production readiness requires genuine verification of:

- Authentication and public OAuth eligibility.
- Persistent database connection.
- Atomic admission and quota transactions.
- Financial configuration.
- Administrative authorization.
- Legal content approval.
- Provider credential configuration.
- Hosting-plan eligibility.
- Rollback availability.

Keep discovery disabled by default until the owner explicitly activates it.

Do not promote a partially configured or mock-backed beta to production.

Provide one consolidated final report containing:

1. Implementation summary.
2. Actual architecture and verified dependencies.
3. Database migrations and security design.
4. Test results by mandatory checkpoint.
5. Remaining unverified gates.
6. Confirmed bugs or limitations.
7. Financial exposure and demonstrated protections.
8. Free-tier limitations and potential recurring costs.
9. Required owner decisions and external configuration.
10. Exact environment variable names.
11. Branch and commit references.
12. Protected Preview URL if successfully deployed.
13. Rollback instructions.
14. Confirmation of no unauthorized paid execution.

Distinguish clearly:

- Implemented.
- Offline-validated.
- Externally validated.
- Pending owner configuration.
- Deferred by design.

The final deliverable must preserve the validated discovery experience while transforming WhatNext Lens into a secure, accessible, bilingual beta with controlled expenditure and a credible foundation for learning from real-world experience.

Prioritize completion, integration, measurable verification and simplicity.

Do not confuse architectural preparation with operational readiness.
