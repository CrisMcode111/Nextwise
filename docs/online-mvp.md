# Online MVP bundle

Build with `python scripts/build_online_mvp.py`. Upload only `.nextwise-online-mvp`,
never the repository root, local memory or reports. The build is isolated from the
existing local project runtime. The source uses the OpenAI Responses API with
structured output and Tavily Basic Search. No provider request runs on startup.

The deployment owner must configure Preview-scoped `OPENAI_API_KEY`,
`TAVILY_API_KEY`, and a random `NEXTWISE_ACCESS_TOKEN` of at least 32 ASCII
characters in Vercel. Give the access code only to authorized testers; the
provider keys stay server-side. Enable Vercel Authentication for the preview,
configure platform rate limits and provider spending limits before activation.
The application token and per-invocation limits do **not** implement a durable
per-user or global spending cap. Do not expose the production domain until an
appropriate access and spending policy is in place.

One discovery invocation permits at most two OpenAI calls and three Tavily
Basic searches, no automatic retries, 2,048 output tokens per model call, a
32,768-byte provider request cap, a 130-second workflow deadline, a 45-second
total budget for each OpenAI request and a 10-second total budget for each
Tavily search. The Vercel function limit is 150 seconds and the browser timeout
is 155 seconds. HTTPX uses verified TLS, does not follow redirects or use proxy
environment variables, and has no automatic retries. An async total timeout and
a daemon transport worker bound the handler's wait; a stalled system resolver
may outlive the handler, but cancellation prevents it dispatching a late request.
Provider response reads are capped by the total request budget. The project
must use Fluid Compute: Hobby's limit is 300 seconds with Fluid Compute, but
only 60 seconds without it.
For `gpt-6.1-terra`, OpenAI's published standard pricing is $1 per million
input tokens and $5 per million output tokens; the conservative request-size
and output caps suggest roughly $0.09 per session for model use, plus up to
three Tavily credits (currently $0.024 on pay-as-you-go), excluding platform
costs, provider overhead, taxes and pricing changes. This is an estimate, not
a billing guarantee. Verify account pricing, model availability and limits
before live activation. See the [model page](https://developers.openai.com/api/docs/models/gpt-6.1-terra)
and [Tavily credits](https://docs.tavily.com/documentation/api-credits).

The UI accepts pasted text, browser-extracted TXT or text-based PDF, and public
GitHub repository URLs. Repository metadata and README excerpts are retrieved
from the fixed `api.github.com` host and must be reviewed as untrusted text. It
stores project text, recent recommendations and choices in browser local storage.
It sends the submitted text and up to ten recent recommendations and decisions
to OpenAI and model-generated public queries to Tavily. The model is instructed
not to include private context in search queries; that instruction is not a
guaranteed privacy filter. Search excerpts
are untrusted data. Returned quotations are checked against Tavily extracts;
they have not been independently checked against publisher pages. Publication
dates are attributed to Tavily metadata and are not independently verified;
publication date does not establish innovation date. Two searches target the
last 90 days and a third permits established technologies. The model judges
novelty, cross-domain transfer and comparative value; classification is not
proof, and a dismissed URL is conservatively suppressed even if it changes.
Model outputs and suitability are hypotheses,
not independently validated benefits. No recommendation is substituted when
providers fail or when no source quotation passes validation.

Research directions are interleaved before filling the exact serialized provider
request budget. A small host list prioritizes likely primary technical sources
within each direction; neither host nor an excerpt establishes reliability.
Full project context and compact history are retained. If they cannot fit with
evidence, the request fails explicitly rather than silently truncating them.
The structured novelty label is a model assessment: an established opportunity
is distinct from a recent development and unknown novelty. A recent label also
requires the exact source quote to contain an ISO date within 90 days and an
explicit release, launch, introduction, announcement or debut term. This
conservative syntax check may reject legitimate recent work and cannot prove
that the date applies to the named development. Inspect the source independently.
Older saved records without the field display novelty as not established.

The browser workspace uses `nextwise.online.workspace.v2`: up to ten explicitly
selected projects, each with its description, latest understanding and results,
and up to 100 source-keyed opportunities with complete available evidence,
decisions, notes, progress and update timestamps. Notes are limited to 4,000
characters and the serialized workspace to 1.5 million characters. Browser quota
can be lower; a failed write leaves the prior saved state intact and is reported.
When a project reaches its opportunity limit, old unmarked, unnoted items may
be removed to make room; remembered, explored and dismissed items are retained.
Descriptions can be edited within a project; use New project for another project.
The access code is never stored. Workspace data is local to one browser and
origin, not synchronized across deployment URLs or devices.

On first use, v1 project-specific choices migrate into their respective projects.
The old global history did not identify its project, so those entries are shown
as unassigned history and are not sent as another project's context. Old entries
without full recommendations are labeled as such. The v1 key is left intact;
malformed or unavailable storage is reported without overwriting existing data.
Only a project's latest ten eligible compact records are sent to discovery.

For non-billable verification on a protected Preview, authenticate to Vercel,
open the page and check the branding, animation, project editor, empty workspace,
local-storage notice and responsive layout. Review existing user-saved content
only if it is already present on that origin. Do not submit discovery or add
synthetic recommendations to the deployed application. The local packaged Chrome
test exercises the complete lifecycle with isolated simulated providers.

Arbitrary website ingestion is not exposed: the earlier ingestion helper
still needs an independently bounded DNS resolver and security review. The
offline fixture tests do not establish model quality, provider compatibility,
deployment security or suitability for live spending. Real validation remains
subject to explicit owner approval of provider calls.

## Controlled live acceptance and release gate

Before end-to-end testing, `python scripts/probe_openai_contract.py` displays
the probe limits without making a request. Only after explicit approval, run the
same script with `--execute-authorized` and the Preview `OPENAI_API_KEY` supplied
through the environment. It sends one synthetic request using the application
model, schema, transport, token cap and timeout, with no Tavily calls or retries.
It emits only status and sanitized diagnostics. At the published standard model
rates, a conservative allowance using the full 32,768-byte request cap as a
token upper estimate and 2,048 output tokens is approximately $0.0431, excluding
taxes and pricing changes; actual account pricing and billing can differ.

After explicit authorization, run one discovery for AI Raw Gourmet using an
owner-reviewed description of its current capabilities. Record the reference
ID if it fails; inspect only the structured stage, category, duration and HTTP
status in logs. Do not repeat automatically. For every returned opportunity,
verify a named AI development, incremental value over existing capabilities,
the difference between publication date and innovation date, traceable source
evidence, the technical application, realistic feasibility, cost and effort,
and a concrete next action. Reject generic advice or unsupported claims. Zero
supported recommendations is a valid outcome, not a reason to weaken checks.
The positive demonstration requires at least one credible genuinely recent,
contextually valuable opportunity; zero results alone does not establish it.
Check autonomous understanding against the owner-reviewed capabilities, inspect
the original evidence and the proposed feasibility and next action, then exercise
Remember, Explore, Dismiss and restoration after reload. This one discovery can
make at most two OpenAI calls and three Tavily Basic searches, without retries;
the cost estimate above is not an enforced spending cap.

Before releasing whatnext-lens.vercel.app, confirm provider model access and
production-scoped environment variables, access protection, platform rate
limits and provider spending safeguards with the owner. Stage a production
deployment without assigning the domain, validate that exact build and obtain
explicit release authorization before promotion. Record the current production
deployment and verify the rollback procedure and protection settings; a
rollback can disable automatic production domain assignment until promotion.
Never use a preview test as proof of production environment compatibility.

For a separate comparison bundle, run `python -c "import sys; sys.path.insert(0,
'scripts'); import build_online_mvp; build_online_mvp.build('.nextwise-online-improved')"`.
This does not update the existing preview. Compare against saved prior results;
provider outputs are nondeterministic and a real comparison requires explicit
authorization and incurs provider usage.

## Refinement verification and release handoff

The default opportunity card shows the project area, identifiable AI opportunity,
expected improvement and proposed application. View full analysis opens the
supporting assessment and evidence; reading it does not change a decision. A
completed discovery has a UTC server completion timestamp displayed in local
browser time. The workspace retains first discovery, latest rediscovery and user
update times separately; older records without a reliable discovery time remain
undated. Rediscovery updates the displayed assessment, not an archived snapshot.
Zero-result discoveries are recorded; clarification and failure do not replace
previous successful results. Discovery remains on demand.

Owner verification after a protected preview is available:

1. Review the compact cards, project areas and View full analysis on a discovery
   already available in that origin, or review the offline fixture browser test.
2. Check the discovery date, local time and temporal notice. Expand a card and
   inspect the source, quotation and assessment without changing its decision.
3. Exercise Remember, Explore, notes, progress, Dismiss and Undo; reload and
   verify persistence. Browser storage is specific to the deployment origin, so
   opportunities from the previous preview will not automatically appear.

Offline fixtures verify contracts and UI behavior, not autonomous semantic
quality. A future live semantic check of the expanded planning scope may use at
most one representative mixed or commercial project, only with explicit owner
authorization for provider charges.

Before production, verify production-scoped environment configuration and model
compatibility; confirm access protection; configure and verify rate limiting and
provider spending safeguards; verify the production deployment, existing
production target and rollback procedure; and obtain explicit owner release
authorization. Existing per-request budgets and access token are not a durable
global spending cap. Platform rate limits and provider spending safeguards must
be verified or configured by the owner; they are not established by this bundle.
