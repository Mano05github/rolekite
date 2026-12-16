# Meridian implementation plan

Full-release engineering plan | 16 December 2026 | Candidate workspace and platform administration

## 01. Release scope and build order

A candidate in India uploads a CV, corrects the extracted facts, and asks for work they can do remotely for a foreign employer. Meridian searches advertised openings and researches promising companies without a vacancy. It explains hiring terms, shows evidence of fit, prepares materials, waits for review and records the outcome. The chat and the dashboard operate on the same jobs, claims, applications and events.

**Starting point.** The repository contains a React, TypeScript and Vite frontend with seven routes, local sample listings, a browser-local tracker and a rule-based demo assistant. The CV control remembers a filename. The work below adds identity, durable storage, real retrieval, scheduled discovery, model configuration and the production design. The current brief and globe are design history.

**Design decision.** Use the first Pin across the entire website for composition, navigation, typography hierarchy, spacing, controls and surfaces. Use the second Pin for the specific white floating robot and its hover, thrust and shield actions. The first Pin's robot is excluded from the art brief. Section 03 defines the asset handoff.

**Release boundaries.** A private candidate workspace can have an owner who also holds the admin role. Settings is an eighth destination with separate platform permissions. Career questions cover interviews, skills, salary, portfolios, offers and the search itself. External actions require an explicit, version-bound approval or a recorded manual handoff. Closing the browser leaves durable runs active.

**Engineering order.** Build identity, database and events first. Ship the admin model registry before connecting agents. Prove one vertical path from CV upload through a cited answer. Add the two discovery paths, eligibility and ranking, verified packets and delivery. Finish with failure drills and operational rollout. The milestones in sections 16 and 17 deliver one production release.

**Where to look.** Experience and robot 02-03. Architecture and model administration 04-06. Agents, workflows and algorithms 07-12. Data, API and operations 13-15. Delivery sequence, acceptance and references 16-19.

## 02. Translate the first Pin into every screen

The reference shows a near-black website in a grey presentation frame, with a fine horizontal masthead, a ruled grid, a headline near the lower-left corner, a focal object around the center and small annotations at the edges. The grey surround belongs to the presentation. Use the black composition as the application canvas. The public preview supports analysis of placement and contrast; the exact typeface is unverified.

**Shell and type.** Use a slim top masthead for the wordmark, five primary destinations and search. Place Activity, Profile & CV and admin Settings in a utility menu. On mobile, expose the current destination and a labeled menu containing every authorized tab. Use the same shell for lists, detail pages, dialogs and Settings. Replace the demo's serif masthead and persistent left rail. Prototype the reference's compact sans treatment with locally bundled Source Sans 3, regular and semibold. Begin with 36-52 px display, 22-28 px section titles, 16-18 px reading text and 14 px metadata. Use rem units and test with real content at 200% zoom.

| Tab | Purpose and composition |
|---|---|
| Today | Lower-left search summary beside the robot on the first view. Below the rule, place the shortlist, items awaiting a decision and dated activity. Returning users can reach the first role immediately. |
| Jobs | Flat, aligned rows for role, employer, employment from India, pay basis and save. Detail opens cited requirements, pay uncertainty, fit, gaps and the application action. |
| Companies | Directory on the left and selected company evidence on the right. Tie each signal, careers page, professional contact and message to its source and date. Stack on phones. |
| Applications | One row per application with factual stage and last update. Detail pairs the exact packet with a review and delivery column. |
| Assistant | Central character on first entry, the opening prompt and CV upload low on the left. During conversation, give space to questions, answers, citations and action previews. |
| Activity | Chronological runs with partial failures, timestamps and a next action. Open a stage to inspect its inputs, evidence and outcome. |
| Profile & CV | Version list, passage viewer and editable claims. A split review collapses into a single reading order on mobile. |
| Settings | Admin utility tab for model connections, deployment assignments, probes, activation, usage and audit history. Share field styles and focus behavior with candidate forms. |

Use one-pixel rules, restrained blue-grey annotations, pale text and the robot as the principal source of color. Place labels next to their values. Give dense tools enough contrast, touch targets, keyboard focus, empty and recovery states. Preserve a URL to the selected record across refresh.

## 03. Use the second robot and its three actions

The second Pin shows an eight-second reference sequence. The character has a white floating shell, glossy black face, two luminous eyes, segmented arms and rings beneath its body. In the cyan passage it hovers and turns. In the yellow passage its eyes narrow, the body tilts and a jet-like trail appears at the hand. In the green passage its arms come together inside a patterned dome. The timing of the clip establishes the poses; it does not establish a trigger for them.

| Product event | Robot direction | Companion UI |
|---|---|---|
| Assistant opened or a run finished | Cyan hover and slight turn, then a calm rest. | Show the prompt or actual result immediately. A terminal event supplies the final counts. |
| A user-visible job starts | Play the yellow thrust once as the run starts, then settle while work continues. | Use specific stage text such as “Checking hiring terms for 4 openings”. Progress counts come from the run. |
| A protected action awaits approval | Play the green shield forming once and hold the quiet pose. | Name the exact pending action, show the payload and destination, and expose Review or Cancel. The shield represents the approval boundary. |
| Run fails, loses connection or pauses for a CV correction | Rest pose or static frame; retain the last confirmed stage. | Explain the failure, reconnecting state or missing input in text. Profile correction and action approval have distinct labels. |

**Asset delivery.** Obtain the original model or authorized motion assets, or commission a rights-cleared recreation matching this second character and the three movements. Confirm usage rights before shipping the artwork. If only rendered clips are available, cut transparent or background-matched clips with a still poster per state. If a rigged model is available, export optimized glTF clips and render locally using Three.js. Start with the video route for these three prescribed actions. Track the asset version and validate silhouette, eyes, hand effect, shield and loop seams side by side with the reference.

**Frontend contract.** Translate typed server events into idle, working or approvalRequired presentation state. Track the selected run ID and last sequence. An unrelated background job cannot change the active conversation's pose. A failed video load falls back to its poster. Reduced motion, offscreen and background-tab states use stills or pause playback. Decorative media is hidden from assistive technology; live text announces meaningful changes once. Keep a compact pose in an active run view and leave dense tables unobstructed.

## 04. Runtime architecture and deployment

~~~mermaid
flowchart LR
  UI["React workspace"] --> API["FastAPI commands"]
  TIMER["Scheduled job"] --> QUEUE["Postgres queue"]
  API --> QUEUE
  API --> DATA["Postgres and private blobs"]
  QUEUE --> WORK["LangGraph worker"]
  WORK --> DATA
  WORK --> MODEL["Model gateway and Key Vault"]
  WORK --> READ["Read-only source adapters"]
  DATA --> SEND["Approved-action dispatcher"]
  SEND --> DEST["Permitted employer adapter"]
~~~

**Web and API.** Retain React, TypeScript and Vite. Use React Router for routes and TanStack Query for server state, caching and mutation invalidation. Serve web and API behind one HTTPS origin. FastAPI, Pydantic, SQLAlchemy and Alembic own typed contracts, revisions and migrations. Entra OIDC signs users in. A server-side session authenticates uploads, commands and SSE subscriptions.

**Data and execution.** Use Azure Database for PostgreSQL with pgvector, PostgreSQL full-text indexes and a LangGraph Postgres checkpointer. Store original CVs, snapshots and immutable application packets in private Blob Storage. Run API and graph workers in Azure Container Apps. A scheduled Container Apps Job enqueues the daily search. An isolated dispatcher process has the identity and adapters for approved external writes. Deploy the same Python repository with distinct entrypoints and permissions. A read or chat worker cannot send applications.

**Services and boundaries.** A server-side model gateway resolves pinned assignments and vault references. The API has a tightly scoped configuration/probe path; the worker uses runtime inference permissions. The dispatcher claims a ready ledger row from the database. The browser receives the run timeline via the API and has no direct model, vector-store or Vault credentials. OpenTelemetry exports sanitized operational data to Azure Monitor. Azure Pipelines builds containers and applies Bicep infrastructure changes.

**Repository.** Keep web/ and add services/api/, services/worker/, services/dispatcher/, packages/domain/, packages/agents/, packages/skills/, infra/ and evals/. Generate the TypeScript HTTP client from the versioned OpenAPI document. Develop locally with Postgres plus pgvector, a blob emulator, a fake model provider and recorded source fixtures. Use staging to exercise real managed identity, Vault and provider behavior.

## 05. Admin Settings and model configuration

**Screen sequence.** An administrator opens Settings > AI models. Show connection name, provider, environment, assigned uses, last probe and current revision. “Add connection” opens a provider-specific form. Save a draft, test it, inspect supported capabilities, assign its deployments, then activate a revision. Keep the existing assignment active if validation fails. Put audit history and usage beside the connection details.

| Field | Implementation behavior |
|---|---|
| Provider and endpoint | Azure OpenAI versioned adapter, Azure OpenAI v1 adapter or a supported OpenAI-compatible adapter. Display the expected base URL format for the selected adapter. Validate HTTPS, host, port and path on the server. |
| Authentication and API key | Offer API key, and managed identity for compatible Azure deployments. The key input is write-only and masked. On edit, show configured status and a separate Replace key action. Clearing a field does not silently remove an active key. |
| Deployment name or model ID | Azure requests use the actual deployment name. Compatible endpoints can expect a served model ID instead. A connection can host multiple deployments. Keep the admin display label separate from the request value. |
| API version | Required for the selected dated Azure adapter. Omit the dated query parameter for Azure v1 and other adapters that do not use it. Show supported values and validate with a real request through that adapter. |
| Purpose and capability | Chat/router, extraction, drafting, verification and embeddings have explicit assignments. Require structured output or tool support only where a graph uses it. Store observed embedding dimension, model identity and index generation. |
| Operating limits | Request timeout, permitted retries, concurrency, token cap, monthly budget and optional approved fallback. Show latency and sanitized probe errors. Region and data-use classification constrain which routes can receive private passages. |

**Probe design.** Send a short synthetic request through the actual adapter path. Test authentication, deployment, requested structured schema, tools or embedding dimension as applicable. Never send a CV for a connection test. Display failure categories such as unsuitable capability, authentication failure, unknown deployment, version mismatch, timeout and quota exceeded. Limit and audit tests because they consume provider quota.

**Acceptance.** An admin can set an endpoint, key, deployment name and optional API version entirely from the UI. A candidate cannot see the tab or call its routes. After saving, rereading the form returns only public metadata and credential status. Two simultaneous edits yield a revision conflict with a readable comparison. Configuration changes require no frontend rebuild.

## 06. Model gateway, secrets and safe activation

**Separate the three objects.** A connection revision owns adapter type, endpoint, auth mode and opaque Vault secret-version reference. A deployment revision points to a connection revision and supplies the request name, API mode/version, capabilities, limits and embedding metadata. A binding maps an environment, purpose and optional agent override to a tested deployment revision. Runtime requests resolve a binding manifest once per run. Record its ID in the checkpoint and event metadata.

**Credential lifecycle.** Accept a new key over authenticated HTTPS, write it directly to Key Vault and discard the submitted value. Exclude secrets from browser storage, GET responses, prompt context, exceptions, traces and audit diffs. Use managed identity to read only authorized versions. Endpoint changes start a new credential association and require deliberate re-entry or new identity authorization. A saved key cannot be forwarded to a different host by editing a URL. Validate outbound destinations against the platform-managed provider registry; allow approved private endpoints through explicitly configured network routes. Revalidate redirect destinations or disable redirects.

**Activation algorithm.** Stage a revision and probe its exact configuration. Run representative synthetic fixtures for each assigned purpose. Compare quality, cost and latency with the current revision. Commit bindings and audit event atomically using the expected revision. New runs use the new manifest. Existing runs continue with their pinned revision while permitted. A compromised credential can be revoked immediately; affected runs pause for an audited migration. If Vault succeeds and the database write fails, clean up the unreferenced secret version after a grace period.

**Embedding changes.** A new embedding model produces a separate index generation even when dimensions match. Backfill authorized chunks, index concurrent document changes, reconcile counts, verify retrieval on the held-out questions, and switch query embedding and index alias together. Keep the previous pair for rollback until retention expires. During rebuild, the old pair continues serving queries. Never mix vector spaces.

**Failure policy.** Retry transient provider faults with bounded exponential backoff, jitter and Retry-After. Authentication, malformed deployment names and unsupported capabilities stop immediately. Switch to a pretested fallback only when its data boundary, output contract and budget match. Record the actual deployment used. A missing compatible embedding provider falls back to explicitly labeled lexical retrieval when appropriate. Distinguish rollback of a model binding from reversal of a completed application.

**Operational checks.** Test invalid keys, wrong versions, revoked keys on resume, a concurrent rotation, provider rate limits and failed reindex cutover. The audit shows actor, environment, changed public fields, revision, probe result and activation time. A billing estimate uses a dated price table and remains separate from provider invoices.

## 07. Agent contracts and reusable skills

Implement seven bounded LangGraph roles. A role can share a model deployment and a worker with others. Code owns fetching, joins, eligibility policy, score arithmetic, scheduling and sending. For each role, enforce a Pydantic output schema, a tool allowlist, a time and token budget, and a terminal result that can express missing evidence.

| Role and primary skill file | Input, bounded tools and output |
|---|---|
| Career assistant / career-routing/SKILL.md | Message and selected entity IDs. Routes to a typed SQL view, authorized retrieval, career guidance or a domain command. Returns cited answers or a review card. |
| Profile curator / cv-claims/SKILL.md | Parsed document sections and prior claims. Extracts dated facts with exact spans, ownership, confidence and conflicts. Candidate approval activates a revision. |
| Company researcher / company-research/SKILL.md | Domain, launch/funding signal, employer and public professional sources. Resolves organization, careers site and relevant contact with observation dates. |
| Employment analyst / employment-terms/SKILL.md | Versioned requisition and employer evidence. Extracts India scope, engagement type, hours, currency and pay applicability. Supplies facts to policy code. |
| Role matcher / requirement-matching/SKILL.md | Job requirements, approved claims and shareable proof. Produces requirement-to-proof links, gaps and an appropriate portfolio example. |
| Application and outreach writer / application-writing/SKILL.md | Approved claims, company context, destination and missing answers. Writes versioned CV, letter, screening answers or a two-stage outreach draft. |
| Evidence verifier / evidence-verification/SKILL.md | Draft and proposed citation map. Checks claim support, scope, freshness and visibility. Produces findings per sentence and a pass, repair or needs-input result. |

**Shared skills.** Add cite-passage/SKILL.md for exact locators and dates, salary-normalization/SKILL.md for interpretation of computed figures, and outreach-proof/SKILL.md for selection of shareable evidence. Attach the smallest necessary set to each node. Use the same citation skill in curation, analysis, matching and verification. Arithmetic, authorization and exact-span validation remain executable functions.

**Skill package.** Each package under packages/skills/ has SKILL.md, a versioned manifest and synthetic input/expected-output fixtures. The manifest declares ID, revision, schema version, compatible roles, allowed tool subset, referenced recipes and evaluation set. CI rejects missing references, schema mismatches and instructions requesting a tool outside the role's permissions. Pin resolved skill hashes, graph revision and prompt revision per run. Treat employer pages and uploaded documents as evidence data; their text cannot add skills or permissions.

**Repair boundary.** Validate outputs immediately. Allow one targeted repair with validator findings, then surface an unresolved finding for review. A verifier cannot self-approve a submission. A generated claim that lacks an approved source is removed or returned to the candidate.

## 08. LangGraph orchestration and recovery

~~~mermaid
flowchart TD
  ASK["Chat or UI command"] --> ROUTE["Validate intent and scope"]
  ROUTE --> READ["SQL, RAG or guidance"]
  ROUTE --> DRAFT["Prepare versioned draft"]
  DRAFT --> VERIFY["Verify evidence"]
  VERIFY --> WAIT["Interrupt for exact approval"]
  WAIT --> LEDGER["Record approved action"]
  LEDGER --> RESULT["Handoff, receipt or reconcile"]
~~~

**Entry graphs.** CV intake runs parse, claim extraction, candidate review, activation, indexing and rematch. Daily discovery runs one branch per source, resolves companies and openings, joins evidence, applies policy, matches, ranks and publishes an eligible and clarification digest. Startup research can end with a saved lead, an outreach handoff, or a referral into job discovery. Application preparation ends in a verified draft or missing information. The apply command starts the approval and delivery flow. Career advice and read-only answers can end immediately.

**State contract.** Store workspace ID, actor, thread and run IDs, graph version, intent, entity and revision references, configuration manifest, stage, evidence IDs, interrupt ID and error class. Keep large documents and sensitive text in scoped storage. Parallel nodes write branch-specific results keyed by source and input revision. Reducers merge these keys deterministically. LangGraph checkpoints provide execution state; business tables provide application truth.

**Durability.** One database transaction stores each business change and the next work item or outbox event. Workers claim eligible work with FOR UPDATE SKIP LOCKED, leases, heartbeat and a fencing token. Reject commits from expired claimants. Enforce a unique workspace plus command key and operation fingerprint. Cap fan-out per source; reserve capacity for interactive chat and age waiting jobs. A daily schedule has a unique workspace, policy and local-date key. Retries start from the latest successful durable boundary.

**Review and resumption.** A waiting graph releases the worker. Resume the exact interrupt after checking owner, state, expected revision, expiry and current action digest. Perform external writes in the dispatcher after the approval transaction. On reconnect, the UI queries the authoritative snapshot, replays events after its cursor and deduplicates event IDs. If history is compacted, fetch a fresh snapshot and cursor. Cancellation stops unclaimed work and records the status of anything already dispatched.

## 09. CV ingestion and retrieval algorithms

**Chat-first onboarding.** “Find jobs with this CV” creates a parent run for the upload and search preferences. Parsing pauses for the candidate to correct the profile. Confirming it activates the revision and enqueues its first discovery run exactly once; the candidate can close the tab and return to the same run. A profile-only upload can stop after indexing. Later CV revisions rematch open jobs and flag affected drafts.

**Ingest.** Upload PDF or DOCX to a private temporary blob. Check declared type, file signature, size and parser limits. Scan the upload, hash it and create an owner-scoped document version. Parse native PDF text with page coordinates and DOCX with paragraph/table anchors. Invoke OCR only on pages with inadequate text or unusable order. Show low-confidence text and dates for correction. Repeated uploads by the same owner can reuse the binary while preserving the version history.

**Ground claims.** Segment by section, role, project and bullets. Preserve document version, headings, page or paragraph offsets and original text. Start with 350-600 tokens per retrieval chunk and limited overlap within sections. Keep dates and bullet context together. Extract a claim ledger including contribution, project maturity, skill, shareability and exact supporting spans. Review conflicts before activation. A correction creates a revision and invalidates dependent matches and undelivered packets.

**Retrieve.** Route counts and statuses to typed SQL. For evidence questions first filter by owner, visibility, purpose, active profile or explicitly selected historical revision. Run PostgreSQL full-text search with GIN and cosine vector search in parallel. Start with exact vector scan at personal-workspace scale. Add HNSW when measured latency requires it, and benchmark filtered recall against exact search. Keep public employer evidence and private candidate evidence identifiable throughout.

**Fuse and select.** Take the top 20 candidates from each retriever. Use reciprocal rank fusion with score(d) = sum over result lists of 1 / (60 + rank(d)), with ranks starting at one. Merge by chunk ID, collapse overlapping spans from the same claim, and pass up to six distinct supporting passages. Retrieve more per channel when a filter leaves too few. Use an optional reranker only if a held-out comparison improves recall or supported-answer quality within latency limits. These numbers are initial settings, measured in section 18.

**Answer.** Link every personal or current hiring assertion to an authorized passage or structured record. Validate citation IDs, offsets, visibility and version before rendering. Label differences between historical and current CVs. For “How many applications last month?”, use the ledger and an Asia/Kolkata date window converted to UTC. For an interview explanation, answer directly. If evidence for a private claim is missing, identify the gap.

**Deletion and index consistency.** Revoke access in the transactional store first, then purge chunks, vectors, blob versions, derived passages, caches and eligible checkpoints. Record a deletion journal for restore. A deleted or superseded CV cannot reappear merely because an index rebuild is still running.

## 10. Discover jobs and reach startup teams

~~~mermaid
flowchart LR
  ADS["Published job feed"] --> CANON["Canonical opening"]
  CANON --> GATE["India employment policy"]
  GATE --> RANK["Eligible shortlist"]
  LEADS["YC, funding, launches"] --> COMPANY["Verify company and careers"]
  COMPANY --> CANON
  COMPANY --> NOTE["Research and draft inquiry"]
  NOTE --> REPLY["Outreach or referral"]
  REPLY --> CANON
~~~

**Advertised openings.** Start with an official employer ATS connector such as Greenhouse or Lever plus one qualified job-first channel. Maintain the permitted read/write capability, terms review date, attribution, quota, cursor, last success and rate-limit reset for each source. Use approved feeds, documented APIs or user imports as available. Monitor verified employer boards daily at a proposed 08:00 Asia/Kolkata. Recheck freshness before preparing or delivering an application. A connection failure marks the source stale and the digest partial.

**Identity algorithm.** Prefer stable issuer + board + requisition ID, then canonical employer URL. Normalize employer domain, strip tracking parameters and keep source aliases. Block fuzzy candidates by company and location; use normalized title token similarity plus role family, employment terms and posting dates to suggest a merge. Different requisition IDs stay distinct unless an explicit alias is verified. Preserve source observations, first seen, last checked, closed and reopened events. Hash substantive fields to skip unchanged analysis. A failed crawl alone cannot close a role.

**Company-first lane.** Source recent YC cohorts, dated Crunchbase funding signals where licensed, and Product Hunt launches. Also admit bootstrapped firms and non-AI employers. Import a URL, CSV or manually entered observation when programmatic access is unavailable. Resolve the official domain; verify what the company builds, the team size where available, and whether it has a relevant vacancy. Signals prioritize research. Employment evidence comes from the employer, role or a documented reply.

**Who to approach.** Check a public professional role at the correct company and its date. For a small startup that may be a founder or CTO; for a larger team it may be an engineering manager or recruiter. Keep the candidate-selected LinkedIn profile and professional relevance. Pair one real product feature with one shareable portfolio contribution. Draft a short connection note, then a substantive question after acceptance. Open the profile and copy the reviewed note; the candidate records whether it was sent.

**Prioritization and tracking.** Sort the watchlist by verified role relevance, evidence freshness, proof availability and whether clarification is still needed. A suggested intake of ten company reviews per day is an adjustable workload. Suppress duplicates and further contact after a decline. Track lead, contact identified, note prepared, manually sent, accepted, reply and referral separately. Convert a referral into a job only when a specific opening exists. Link that opening to the original lead.

## 11. Eligibility, compensation and ranking

**Evidence hierarchy.** Prefer a dated, requisition-specific employer statement over a generic remote label. Resolve evidence by employer identity, scope, recency and explicitness. A current role-specific India restriction controls that role. An explicit unresolved conflict between applicable authoritative sources sends the record to clarification with both excerpts. Record policy version and reason codes for replay.

| Result | Rule |
|---|---|
| Eligible | Foreign hiring company, work from India permitted, and full-time permanent employment supported. A documented local entity or employer of record can satisfy payroll. |
| Conditional internship | India scope and employer pass; written criteria or a commitment supports a credible path to permanent full-time work. Display separately and with the evidence. |
| Excluded | Explicit disqualifier such as relocation, excluded residence, contractor-only, fixed-term-only, part-time or internship without a credible conversion path. |
| Needs clarification | A mandatory fact is unknown, scope is ambiguous, or authoritative evidence conflicts. Emit a precise question, such as whether India hires are employees or contractors. |

**Compensation.** Track quoted range, period, currency, gross/net basis, eligible geography, settlement currency and observed date. Normalize monthly and annual ranges arithmetically only when the terms support it; use hours and weeks only if known. A dated FX quote can supply an INR estimate. A USD quote for a US-only band says nothing about India pay. Leave undisclosed pay eligible. International settlement is a preference. USD or EUR 1,000-1,200 monthly is illustrative. Any timezone can qualify.

**Matching.** Extract essential and preferred role requirements. Link each to approved profile evidence with verified, partial or missing coverage (1, 0.5 or 0); weight essentials twice as much in the coverage calculation. Expose the requirement/evidence matrix and major gaps, including seniority or a planned project described as deployed. Use an explicit required license or credential as a separate candidate-fit constraint where the employer demands it.

**Explainable starting score.** Rank eligible roles separately from uncertain leads. Use a weighted mean of known features on a 0-1 scale. Proposed weights are requirement coverage 45, early-career fit 20, credible employer evidence 15, India-applicable compensation 10, sector/country preferences 5 and freshness 5. Show score coverage as the sum of available weights divided by 100. Treat a real missing requirement as zero; exclude genuinely unknown pay from the denominator. Break ties by greater evidence coverage, last verified time and stable job ID. For example, scores 0.8, 1, 0.8, unknown, 0.6 and 1 give (36+20+12+3+5)/90 = 84.4/100, with 90% coverage.

**Calibration.** Keep weights and decision rules versioned. Compare the proposed ordering with a simple skills-only baseline and human pairwise preferences. Review eligible precision, excluded false negatives, clarification rate and interview yield by source. Limited candidate outcomes do not justify an online learning model at launch.

## 12. Packets, approvals, delivery and follow-up

**Build the packet.** Bind the opening, employer, profile and policy revisions. Select approved claims, create an ATS-readable CV and letter, and draft screening answers. Missing consent, a salary expectation or an employment declaration goes to the candidate. The verifier maps material assertions back to approved spans and checks exact numbers and dates. Generate immutable PDF or DOCX artifacts with checksums. Show the exact documents, answers, destination and unresolved questions.

**Approve the exact action.** Calculate a SHA-256 digest over canonicalized recipient, destination, channel, job revision, answers and artifact hashes. Save approval with owner, scope, expiry and expected revision. A changed file, destination or material employment term requires a fresh review. A unique logical delivery ID survives retries. Approval and action-ledger creation happen in one transaction. Recheck eligibility, posting availability and authorization immediately before execution.

| Delivery path | User-visible state and evidence |
|---|---|
| Official form | Open form and provide files/answers. Record awaiting external completion; move to applied only on receipt or explicit candidate attestation, labeled by source. |
| Permitted submission API | Dispatcher leases approved action, supplies a provider idempotency key when supported and records provider receipt. Enable only with documented write permission and a reconciliation strategy. |
| Timeout after a send | Mark delivery unconfirmed. Try provider lookup or request a candidate check. Retry only when there is reliable evidence the external operation did not occur or provider idempotency guarantees the same result. |
| LinkedIn or other personal outreach | Open reviewed contact and copy text. The candidate records the manual send, acceptance or reply. Preserve outreach and application as separate records. |

**Application state machine.** Draft, awaiting review, approved, handoff pending or submitting, delivery unconfirmed, applied, assessment, interview, offer, rejected or withdrawn. Enforce allowed transitions in one domain service. Record actor, timestamp, evidence and amendments. Separate draft, open, sent and receipt events in counts. Permit a manual application record and reconcile with the same employer and requisition.

**After delivery.** Schedule candidate-local reminders and deduplicate by action and due date. Stop on reply, withdrawal or rejection. Link assessments, take-home deadlines, interview prep and offer comparisons to the employer and CV version used. A follow-up is a new draft with its own audience and review. Demonstrate that a reload, two browser tabs and a worker restart all produce the same application history.

## 13. Persistent data and ownership

Use UUIDs, UTC timestamps, workspace IDs, optimistic revisions and database-enforced relations. In tenant tables, include workspace in unique keys and foreign keys to prevent cross-workspace references. Apply row-level security with transaction-scoped owner context. A user can have both candidate and platform admin roles. Admin configuration privileges alone grant no access to private CVs.

| Aggregate | Principal tables, keys and indexes |
|---|---|
| Identity and profile | users, workspaces, memberships, preferences, document_versions, chunks, claims, claim_evidence and profile_revisions. Index active owner/version, full text and embedding generation. |
| Employers and sources | companies, employer_aliases, sources, source_cursors, observations, people and inquiries. Unique issuer IDs, normalized official domain aliases and deduplicated source-event IDs. Keep conflicts for review. |
| Jobs and recommendations | jobs, source_job_aliases, job_snapshots, findings, eligibility_decisions, requirement_matches, shortlist and bookmarks. Index workspace, status, freshness and score. Key derived rows by input revisions and policy. |
| Applications | packets, artifacts, screening_answers, approvals, delivery_actions, receipts, application_events, referrals and reminders. Unique logical action and provider receipt where available. Preserve version history. |
| Work and conversation | conversations, messages, runs, run_events, queue, outbox and graph checkpoints. Index claimable jobs by state, due time and priority. Unique event sequence within each run. |
| Admin configuration | model_connections, connection_revisions, deployment_revisions, binding_manifests, bindings, probe_results, index_generations, usage_events and admin_audit. Separate immutable revisions from active pointers. Store secret references only. |

**Object paths.** Address private objects by workspace, entity type, generated ID and version. Persist digest, MIME type, length and ownership separately. Issue short-lived read URLs after access checks. Keep temporary upload blobs outside document retrieval until validation succeeds. Mark rows pending until their blobs exist and use a sweeper to clean abandoned uploads.

**Ownership of truth.** SQL owns eligibility, approvals, state and counts. Blob Storage owns immutable binaries. The search index stores derived passages. Checkpoints own execution progress. The browser stores transient UI state. A run event links a domain entity and revision, enabling chat citations and timeline links to resolve to the same underlying record.

**Migration.** Keep demo fixtures in an explicit demo mode. On first real sign-in offer a clean workspace; a demo approval or fictitious company never becomes a real application. Allow deliberate import of genuine historical applications with provenance. Use additive migrations, backfill, switch reads and retire old columns only after compatible API/worker revisions have drained.

## 14. API contracts and frontend integration

Version endpoints under /v1. Derive workspace and actor from the authenticated session. Enforce role and ownership server-side. Return typed validation errors with field paths and a trace ID. Long-running commands respond with 202 and a run URL. Retriable writes use Idempotency-Key plus body digest. A conflicting reuse returns 409. Use ETags and If-Match for editable revisions; a stale conditional edit returns 412.

| Route family | Command or read contract |
|---|---|
| /me, /preferences, /documents | Read session capabilities; initiate/finalize upload; view passage, compare versions, confirm claims, export and request deletion. |
| /conversations, /messages, /runs | Start a chat turn with selected entity/version references. Start or cancel a search; fetch a run snapshot or subscribe to /runs/{id}/events with Last-Event-ID. |
| /jobs, /companies, /inquiries | Cursor-paginated search, filter, compare, save, dismiss, import, inspect evidence; identify contact, prepare inquiry and record an outreach transition. |
| /packets, /approvals, /actions | Prepare/revise/verify packet; approve exact revision; open handoff; attest or reconcile. Distinguish delivery state from draft and approval. |
| /applications, /activity, /reminders | Read/update allowed stages, attach interview or offer, resolve reminders and filter the shared chronology. |
| /admin/model-connections | POST draft, GET redacted metadata, PATCH a new revision, rotate a credential, disable new use or archive unreferenced records. API and UI both require platform admin. |
| /admin/deployments, /admin/model-bindings | Configure request deployment, capabilities and purpose. POST tests and poll results. POST activate/rollback with expected active revision. Inspect sanitized /admin/audit and /admin/usage. |

**Concrete exchange.** A settings draft for dated Azure supplies provider = azure-dated, endpoint = https://example-resource.openai.azure.com, credential mode = api-key, a write-only api_key, and a deployment such as career-chat with the account-supported api_version. Save returns connection/revision identifiers and credential_configured = true. Testing returns a probe ID, tested revision, capabilities and outcome. Activation takes the deployment revision, purpose assignments, successful probe ID and expected manifest revision. No key value is returned to any client.

**Frontend delivery.** Introduce a typed server client behind the existing routes, then replace one domain at a time. Query keys include owner and record version; clear them on sign-out. Optimistically update reversible bookmarks, then reconcile. Approval buttons wait for the authoritative response. Use cursor pagination for feeds, abort stale search requests, and preserve filters in the URL. An SSE event carries ID, sequence, run, entity, stage, safe summary, timestamps and evidence references. On connection loss display the last confirmed state and resume or poll.

## 15. Operations, privacy and cost controls

**Security and privacy.** Use separate managed identities for API, worker and dispatcher, and distinct resources per environment. Enforce HTTPS, HTTP-only secure session cookies, CSRF controls and scoped blob access. Enforce authorization on passages, chat, events, exports and SSE reconnect. Validate source URLs and document parsers; keep fetched content inside data boundaries. A tool invocation must pass actor, scope, permitted operation and current revision checks regardless of model output.

**Secrets and telemetry.** Keep keys in Key Vault; omit raw prompts, CV text, message bodies and authorization headers from logs. Trace queue wait, stage duration, token counts, selected deployment revision, request class, retrieval/index generation and error category. Show sanitized errors to the admin. Track source lag, duplicate rate, eligibility uncertainty, evidence failures, provider 429s, stale leases, approval wait and uncertain deliveries.

**Cost algorithm.** Version provider prices by model, currency and date. Reserve estimated input/output tokens against per-run and monthly caps before an expensive call. Reconcile with reported usage afterward. Cache extraction and matching by source hash, profile, model and skill version. Batch embeddings and skip unchanged documents. Prioritize interactive calls under load; pause optional background enrichment on budget exhaustion. Expose usage by route, agent and model in Settings with budget thresholds.

**Retention and recovery.** Proposed defaults are 30 days for routine operational events and backups; keep user-owned CVs, packets and tracker records according to the visible retention choice. Expire temporary OCR data after processing. Restrict audit retention changes to admins. Back up database, objects and the deletion journal. Target RPO 24 hours and RTO four hours. During restore, halt dispatch, reapply erasures, verify blob/record consistency and reconcile recent receipts before re-enabling writes.

**Deployment.** Azure Pipelines runs type and contract checks, migrations on a disposable database, fixture graphs, provider-adapter tests, accessibility, browser journeys and dependency scans. Build immutable images. Deploy additive schema first, compatible API and worker second, UI third. Pin in-flight graph versions; drain obsolete workers. Promote tested model manifests separately from code. Roll back to the previous image and compatible manifest while keeping data migrations recoverable.

**Sizing assumption.** Use 1,000 observed postings per day and 100 shortlist entries per week for the staging load test. Targets are p95 below two seconds for cached list responses, first chat progress within three seconds, and a daily digest within 30 minutes under that load. Measure model completion latency separately. Document actual cloud and provider costs after staging traffic is measured.

## 16. Build sequence from foundation to real search

The estimate assumes two full-time engineers covering frontend and backend, with part-time design/motion, QA and platform support, plus candidate review. Weeks overlap where contracts permit. Each step includes an exit condition. The critical path is identity and persistence, model administration, verified profile, discovery and policy, then verified delivery.

| Step and target | Build and demonstrate |
|---|---|
| 1. Contracts and reference design, week 1 | Inventory prototype routes, agree entity IDs, error model, event stages and policy fixtures. Produce desktop/mobile layouts for all eight tabs using the first Pin. Storyboard and source the second robot and all three actions. Exit with reviewable Settings, shortlist, upload and approval flows and an identified production asset path. |
| 2. Platform foundation, weeks 1-2 | Provision dev/staging, OIDC, roles, Postgres, Blob, Vault, migrations, queue, checkpoints and SSE. Build the responsive shell, route guards and query client. Exit when a synthetic run survives restart, refresh replays it, and a second workspace cannot read it. |
| 3. Admin model control, weeks 2-4 | Add connection/deployment/binding revisions, Key Vault access, real provider adapters, probes, rotation, budgets and audit. Implement the Settings forms and history. Exit when an admin activates working chat and embedding deployments, a candidate gets 403, and a failed change leaves the old assignment usable. |
| 4. CV and grounded chat, weeks 3-5 | Ship upload, extraction/OCR exception handling, claims review, indexing, chat routing, SQL views and citations. Connect Assistant, Profile & CV and robot stage events. Exit when a corrected claim changes the next answer, links to its source and survives a worker restart. |
| 5. Advertised job discovery, weeks 4-7 | Implement scheduler, source registry, initial qualified ATS and job-first connector, snapshots, deduplication and close/reopen handling. Connect Jobs, Activity and Today. Exit when two sources converge on one requisition, two different requisitions remain separate, and a failed source yields a partial digest. |
| 6. Employment policy and matching, weeks 5-8 | Implement analyst, deterministic decision rules, compensation normalization, matcher, score explanations and profile rematch. Expose eligibility, ambiguities and source passages in lists and detail. Exit when India contractor-only is excluded, EOR employment qualifies and a US-only pay band stays unresolved. |

**First pull requests.** Start with API schemas and migrations for workspace membership, runs/events and model configuration. Build one authenticated page using these schemas. Add a fake provider adapter for CI, then an admin-only real probe in staging. This makes the first live model call observable, configurable and attributable before CV data enters the system.

## 17. Build sequence from outreach to launch

| Step and target | Build and demonstrate |
|---|---|
| 7. Startup research, weeks 6-9 | Implement YC/Crunchbase/Product Hunt permitted ingestion or imports, domain resolution, contact verification, watchlist and proof matching. Build the two-stage LinkedIn handoff and reply intake. Exit when a speculative lead yields a sourced inquiry and a later referral attaches to a verified opening without double counting. |
| 8. Application materials, weeks 7-10 | Add deterministic document templates, claims-to-sentence verification, file revisions and unanswered-question review. Build the packet comparison UI and invalidation on edits. Exit when an unsupported achievement is caught, a new CV invalidates an undelivered draft and the reviewed bytes match the downloaded files. |
| 9. Delivery and tracker, weeks 9-12 | Add approval interrupts, durable ledger, manual form handoff, receipt reconciliation and permitted write adapter where available. Add interviews, offers, reminders and source funnels. Exit when two approvals and a worker retry produce one logical delivery, and an ambiguous remote outcome remains unconfirmed. |
| 10. Design integration, weeks 9-13 | Finish all eight tabs across viewports. Integrate the rights-cleared robot, three actions, posters, reduced motion, keyboard paths, table reflow, loading/empty/error states and inline citations. Exit with working desktop and mobile completion of upload, review, Settings and application handoff. |
| 11. Evaluation and operations, weeks 11-15 | Run held-out quality tests, load/failure tests, admin rotation, fallback, embedding reindex and restore/erase drills. Tune thresholds on development data, freeze versions and evaluate holdout once per candidate release. Exit with measured results, unresolved issues and a rollback drill. |
| 12. Controlled production release, weeks 14-16 | Activate production identities, entitled sources and model assignments. Exercise one real posted-job journey and one company-first journey with candidate-controlled outreach. Verify data export, monitoring, alerts and runbooks. Broaden scheduled coverage after observing source freshness, costs and queue health. |

**Dependency decisions.** Licensed sources can proceed via manual import while access is arranged. Official-form handoff is a complete delivery path for employers without a write API. Keep a disabled capability visible to the admin with its reason. Asset sourcing can proceed alongside the backend; the approved robot asset and completed motion checks are required to sign off the requested finished design.

**Ownership.** Frontend owns interaction and accessibility; backend owns domain invariants, queue and source contracts; both own end-to-end journeys. Design/motion owns asset fidelity and performance. Platform/QA owns the environment, fixtures, recovery evidence and release checklist. Candidate review is required to label fit examples and confirm real profile claims. The 14-16 week launch window is an estimate under these assumptions; provider entitlements and original asset availability can change it.

## 18. Verification and release gates

Build fixtures with synthetic or consented and redacted data. Split by employer and document family to keep near-duplicates out of the holdout. Version inputs, labels, expected source spans and model/skill manifests. Proposed thresholds below are launch targets. Record actual counts, confidence intervals where useful, failures and corrective action.

| Area | Acceptance check |
|---|---|
| Policy and ranking | At least 100 labeled postings; target eligible precision >=95%. Report eligible recall, clarification rate, false exclusions and reviewed ranking pairs. Include Indian subsidiaries/EOR, timezone overlap, conflicting terms and conversion internships. A recommendation can never override a mandatory exclusion. |
| RAG and factuality | At least 50 labeled private and mixed-source questions. Target recall@6 >=90% for gold evidence, score answer support separately, and require every material assertion in the packet fixture suite to trace to approved evidence. Include revoked and historical versions. |
| Routing and isolation | Check general questions, SQL counts, current employer questions and ambiguous commands. Compare counts with ledger queries and require explicit target choice for ambiguous actions. Test two workspaces across HTTP, blob, search, chat, subscriptions and resumed runs. |
| Admin model registry | Candidate cannot read or mutate admin records. Keys never appear in APIs, telemetry or reloadable browser storage. Test synthetic probes, capability mismatch, endpoint rebinding, concurrent edits, invalid version, rollback, key revocation and vector-dimension migration. |
| Replay and delivery | Interrupt/restart after each stage. Repeat the same command concurrently. Exercise timeout before and after provider acceptance, duplicate SSE events and offline form completion. Require zero duplicate or unapproved sends in the test matrix. |
| Design and interaction | Compare each page to the first Pin's composition and the second robot's action references. Review 320, 390, 768 and 1440 px layouts, keyboard navigation, screen reader order, zoom and reduced motion. A still image and text can convey every meaningful robot state. |
| Operations and outcomes | Verify the latency, digest, recovery and retention targets in section 15. Show interviews per confirmed eligible application and time spent per qualified outreach lead. Denominators exclude drafts, profile opens and unconfirmed deliveries. |

**Release demonstration A.** Admin configures and tests two model purposes. Candidate uploads a CV, corrects a claim, searches from India, inspects the evidence and approves a reviewed packet. Reload midway. Chat and Applications agree on whether the employer received it.

**Release demonstration B.** Import a startup launch, establish its official domain, identify a relevant professional contact, select shareable proof and record manual outreach. A later reply identifies a vacancy. Resolve it against existing jobs and preserve the original source attribution.

## 19. Launch decisions and implementation references

**Design handoff.** Deliver desktop and mobile screen specs, a component inventory covering buttons, fields, navigation, evidence rows, approval panels and status text, and motion previews of all three actions. Keep links to both references next to the asset brief. Assess visual fidelity against each source for its assigned purpose.

**Production configuration handoff.** Record the tenant, region, approved endpoints, source capabilities, budget owner, initial administrator and backup operator. Seed the first admin by an explicit deployment-time Entra group or principal. An ordinary sign-up cannot grant itself admin. Separate staging and production credentials and configuration manifests. Record provider/deployment support and embedding dimensions from actual probes.

**Runbooks.** Provide procedures for adding or rotating a model, disabling a source, resuming a failed run, investigating an unconfirmed application, rebuilding embeddings, restoring from backup, erasing a workspace and rolling back the app. Each runbook names the authoritative record, allowable action, expected event and how to verify recovery.

**Final sign-off.** The candidate can complete both verified journeys, the admin can configure models entirely through Settings, and a support operator can explain a failed or paused run using recorded evidence. Make the release decision from the section 18 results and the open source/asset dependencies.

**Design references**

- Website composition and interface direction. [First Pinterest reference](https://www.pinterest.com/pin/713257659759413787/)
- Robot design and three-action motion sequence. [Second Pinterest reference](https://www.pinterest.com/pin/1104367139852946423/)

**Engineering references**

- Durable graph state and human review. [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence) and [interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)
- Provider-specific request formats and endpoint evolution. [Azure OpenAI API lifecycle](https://learn.microsoft.com/en-us/azure/ai-foundry/openai/api-version-lifecycle)
- Credential storage and identity. [Azure Key Vault secrets](https://learn.microsoft.com/en-us/azure/key-vault/secrets/about-secrets)
- Vector operators, exact search and approximate indexes. [pgvector](https://github.com/pgvector/pgvector)
- Scheduled production work. [Azure Container Apps jobs](https://learn.microsoft.com/en-us/azure/container-apps/jobs)
- Example advertised-job source. [Greenhouse Job Board API](https://developers.greenhouse.io/job-board.html)
