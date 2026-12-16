# International remote career platform

Full implementation proposal and technical specification, 15 December 2026

## Product decision

Build a private web platform where a candidate uploads a CV, reviews what the system understood, discovers international remote jobs, prepares and approves applications, reaches out to suitable startup teams, and tracks outcomes. One conversational assistant coordinates seven specialist roles in LangGraph. Chat, the job board, and the activity timeline use the same records and commands. Closing the browser leaves scheduled and in-progress work running.

**Give the chatbot broad career scope.** It should answer questions about skills, offers, company research, interviews, negotiation, portfolio gaps, and the candidate's search history. A question such as “How do I explain a backend design decision?” deserves a direct answer even with an empty shortlist. A question such as “Which employers replied?” needs the actual tracker. General conversation outside work can be offered through an ordinary answer-only route if desired. The proposed release focuses evaluation and funding on career help.

**Design for one candidate with a private workspace.** The data model scopes every private object to an owner from day one. Proposed deployment uses Azure, Azure DevOps, PostgreSQL and a Python worker. Model deployment, cloud region, source entitlements, and spending limits are configuration decisions for the owner. The full release includes operations, restore, and deletion. Delivery milestones below are engineering dependencies within that release.

**A successful journey.** Upload a CV and correct a project marked as deployed when it was only designed. Ask for permanent Python jobs available from India and see why one qualifies and another needs a payroll answer. Prepare a packet from the corrected facts. Approve it, apply via the supported route, and see its receipt or outstanding manual step. A later question about the application returns the same status as the dashboard.

**Three product outcomes.** Measure review time per viable opening, interviews per eligible application, and time per eligible opportunity produced by startup outreach. Count speculative leads, replies, applications and offers separately. These measures reveal whether additional automation helps the candidate secure worthwhile employment.

**Reading order.** Product experience and architecture come first, followed by agent contracts, graphs, retrieval, discovery, outreach, database and APIs, external actions, production operations, delivery milestones, and release tests.

Design inputs are the supplied *International Remote Job Discovery and Application Platform* specification (sections 3–14) and the project note *Startup discovery, portfolio evidence, and direct outreach*. The speaker's recommended research route is described in the [Tamil video, from 5:29](https://www.youtube.com/watch?v=b1aMJnvVe-E&t=329s).

## Platform experience and chatbot scope

| Surface | What the candidate sees and can do |
|---|---|
| Home and activity | Morning digest of new eligible jobs, unresolved questions, promising companies, drafts waiting for review, reminders, and partial source failures. Open a run to see stages, evidence links, timestamps, and the next action. |
| Jobs and job detail | Filter by India eligibility, employment type, role, company, source, freshness, fit and pay. Save, dismiss, clarify, prepare, or apply. Compare two postings. A detail view shows official link, supporting sentences, missing information, salary basis, and duplicate history. |
| Companies and outreach | Watchlist with product, dated launch or funding signal, careers page, relevant public professional contact, matching portfolio feature and interaction history. Open LinkedIn, review a note, record a send or reply, and link a resulting vacancy. |
| Profile and evidence | Upload PDF or DOCX, compare CV versions, correct extracted facts, specify shareable portfolio material, manage preferences, export or delete private records. Highlight the original passage behind a claim. |
| Applications and interviews | Preview exact resume, letter and screening answers. Review delivery channel and approval, open an official form, record a receipt, change status, see follow-ups and interview preparation. |
| Chat | Start from any job, company, application, or run. Context chips identify the selected record and CV version. Stream the answer and surface citations, review cards, and links to the corresponding platform screens. |

### Four kinds of conversation

**Personal or document questions** use authorized CV or job passages. **Counts, dates and status** use typed database queries. **General career guidance** can use model knowledge for stable topics and permitted current sources for market-sensitive claims. **Requests to act** invoke named commands with a preview where approval is required. “How would you apply?” explains the process. “Prepare my application” creates a draft. “Submit this version” opens the exact approval card. A vague “yes” in another conversation cannot approve a packet.

Scope all tools to the signed-in candidate. Use source links and dates for live hiring claims. When evidence is absent, say which fact is missing and offer the relevant clarification action. A general question should never silently load a private CV or change a search preference. Make drawers, tables, uploads, citation jumps and approval controls keyboard accessible, with labeled states and text alternatives to progress indicators.

## System architecture

Use one repository and three deployable processes. The web client renders the platform. The API owns identity, validation and domain commands. The worker runs both interactive and scheduled graphs. A managed PostgreSQL database serves a single candidate well and keeps job state, retrieval permissions, work queues and approvals transactionally consistent.

```text
Candidate browser: chat, job board, review, activity
                         |
                   HTTPS / SSE
                         |
              FastAPI and domain commands
                 |                  |
       PostgreSQL + pgvector    Private blob storage
       records, jobs, events    CVs, exports, packets
                 |                  |
                 +---------+--------+
                           |
                Python LangGraph worker
                  |        |         |
             Model API   Sources   Permitted action adapters

Scheduled Azure job -> same API/queue -> same worker
```

**Runtime choices.** Use React with TypeScript for the web client. Use FastAPI, Pydantic, SQLAlchemy and Alembic for endpoints, contracts, persistence and migrations. Use LangGraph StateGraph with typed state, a PostgreSQL checkpointer and human interrupts. PostgreSQL full-text search plus pgvector supports retrieval. Azure Blob Storage holds encrypted files. Use Azure Container Apps for the API, web and worker, an Azure Container Apps scheduled job to enqueue discovery, and Azure Database for PostgreSQL with the vector extension enabled. [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence) and [Azure Container Apps jobs](https://learn.microsoft.com/en-us/azure/container-apps/jobs).

**Process boundaries.** API writes business records and an enqueue or outbox row in one transaction. Workers lease queue rows with expiry and heartbeat. Give interactive chat priority with reserved capacity and age background jobs to prevent starvation. A dialog thread can reference a durable background run, then disconnect. Server-sent events (SSE) stream user-visible progress with an event cursor and polling fallback. The database remains authoritative after refresh.

**Model boundary.** Select a structured-output chat deployment and one embedding deployment. The Azure-hosted baseline uses Azure OpenAI subject to regional availability and data-processing settings. Record model, graph, prompt, policy and embedding versions per run. Model replacement requires fixture evaluation and an embedding-index migration when dimensions or embedding models change.

## Agent contracts for intake and research

Seven model-backed roles cover distinct reasoning tasks. Each role receives an allowlist of tools, typed inputs, expected outputs and a representative quality check. A role is a reusable graph node or bounded subgraph. Several roles can share one model deployment and worker process.

### 1. Career assistant

**Input and tools.** User message, explicitly selected entity identifiers, thread context and current workspace. Use read-only job and activity queries, scoped passage retrieval, approved research sources, and named commands for drafts or runs.

**Output and check.** Produce an answer with citations, a job comparison, an interview brief or a typed action proposal. Route ambiguous references such as “apply there” to a record choice. Test a general interview question, a personal evidence question, a live salary question and a request to apply. Only the last should open an application flow.

### 2. Profile curator

**Input and tools.** Parsed sections of the uploaded CV and optional portfolio references supplied by the candidate. Read the current claim set and compare dates, skill context, ownership, project status and evidence visibility.

**Output and check.** Return proposed claims with document version, locator and exact supporting span, plus conflicts requiring correction. The candidate confirms a version or reviews only changes. An undated technology mention stays a skill mention. A concept cannot become a deployed system. Missing contact or screening fields remain unanswered.

### 3. Company researcher

**Input and tools.** Company name or domain, discovery signal, official product or careers pages and permitted public professional references. Identify the employer, dated signal, evidentiary basis for quality, and a hiring-relevant person when supported.

**Output and check.** Return a company brief, official board, relevant observations, and a sourced role or candidate-selected LinkedIn profile. Flag conflicting identities for review. Test two same-named companies and a credible bootstrapped company with sparse funding data. Missing funding creates an unknown field.

### 4. Employment and compensation analyst

**Input and tools.** Dated job snapshot, employer evidence and country-specific employment information. Extract residence, payroll entity, employee classification, fixed term, internship terms, schedule, pay range, currency, period, and applicable geography. Currency conversion is a dated calculation in code.

**Output and check.** Return evidence-backed findings with scope and uncertainties. A deterministic policy node decides eligibility. Test a worldwide advertisement with an India contractor restriction, a UK company using an Indian employer of record, and an advertised US pay band with unknown India pay.

## Agent contracts for matching and applications

### 5. Role and portfolio matcher

**Input and tools.** Eligible or unresolved job, required and preferred responsibilities, approved profile version and permitted proof of work. Search exact skills and semantically related responsibilities.

**Output and check.** Link each material requirement to a claim, a partial match or a gap. Pick one shareable example and explain why it fits the team. Compare a Python role with strong project evidence to an AI role with keyword overlap and a material seniority gap. A stretch recommendation must explain the employer's flexibility.

### 6. Application and outreach writer

**Input and tools.** Approved claim identifiers, job or company brief, approved templates and candidate-supplied screening answers. Can draft a tailored CV, cover letter, screening answers, connection note, fuller outreach message, or follow-up. Has access to draft storage.

**Output and check.** Return versioned artifacts and a mapping of each material candidate statement to approved claims. Flag questions needing the candidate. Generate downloadable application documents with a simple ATS-readable layout. Check that stronger wording cannot create a new achievement, metric, qualification or disclosed private link.

### 7. Evidence verifier

**Input and tools.** Exact draft text, claim links, approved source spans, public citation visibility, job evidence and latest profile and posting versions. Start with deterministic completeness and reference checks, then use a separate model pass to compare meaning.

**Output and check.** Return pass or specific unsupported statements, contradictions, missing answers and suggested corrections. Route at most one automatic rewrite through the writer, then show remaining issues. The submission service independently checks approval and current versions. Test a changed date and a plausible invented achievement that includes a real but irrelevant citation.

### Ownership of the original twelve responsibilities

| Original responsibility | Production owner |
|---|---|
| Master orchestrator, tracker and follow-up | LangGraph edges, scheduler, run and event tables, tracker and reminders. The career assistant explains results and prepares interview briefs. |
| Company scout, company analyst, job scout | Permitted source connectors discover companies and jobs. The company researcher investigates evidence and people. |
| India eligibility, employment type, compensation | One analyst reads the same source text once. Separate typed findings feed independent, testable policy and currency functions. |
| Profile matching, application preparation, verification | The matcher, writer and verifier have distinct inputs and permissions. The profile curator supplies approved facts. |
| Human approval and submission | Authenticated review UI, domain policy and adapter. Only the execution service can perform an approved external action. |

## LangGraph execution and recovery

| Graph entry | Nodes, decisions and terminal states |
|---|---|
| CV uploaded | Validate and store file, parse or OCR, segment, extract claims, interrupt for profile review, activate approved version, index evidence and enqueue discovery or rematching. Failed parsing routes to repair or a text alternative. |
| Scheduled or requested search | Fetch per-source cursors, normalize, deduplicate, refresh evidence. Fan out company and terms research where independent. Join versioned findings, apply policy, match, rank, publish digest. One source failure yields a partial run with its retry state. |
| Company inquiry | Research signal, confirm identity, check careers page, find relevant public contact, match proof, draft, verify, interrupt for review, hand off or send through a permitted channel, track reply. A real opening starts or joins the job graph. |
| Prepare or apply | Load current job and profile, assemble packet, verify, interrupt for candidate decisions, bind approval to exact contents, revalidate, execute eligible delivery route, reconcile outcome and update timeline. |
| Chat turn | Resolve intent and selected entities, choose SQL, scoped retrieval, general knowledge, current research or a command, synthesize answer and citations. Send long-running work to a separate run and return its activity link. |

**State contract.** Persist workspace ID, thread ID, run ID, graph version, entity IDs, profile and job versions, policy version, current stage, evidence references, pending review ID, attempt count and failure code. Keep CV bytes, secrets and browser sessions outside model state. Checkpoints resume computation. Domain records govern published results, approval and delivery. [LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts).

**Crash behavior.** Nodes upsert derived results using stable input-version keys. Parallel branches own separate state keys and merge by entity and version. Resume a waiting thread using its checkpointer and typed response after verifying the current owner and interrupt ID. Replayed nodes may run again. Place irreversible I/O behind a unique action ledger and transactional outbox. If a remote service may have accepted a request, reconcile before any further send.

**Bounded execution.** Proposed defaults are two retries for transient read failures with backoff and jitter, one draft correction, and a per-run token and wall-time budget. Treat access denial, missing evidence, rate limiting and provider outages as distinct outcomes. Respect source retry guidance. Allow cancel at safe stage boundaries and expose completed work. Daily and manual runs can share the same job without duplicating an application.

## Resume ingestion and retrieval-augmented generation

Retrieval-augmented generation (RAG) supplies the model with relevant source passages at answer time. It is appropriate for explaining a job requirement or connecting it to a verified project. An exact count of interviews belongs in SQL. Approval is a signed-in action. A chat message, retrieved document, or plausible model answer cannot create an approval.

**Ingest.** Accept PDF and DOCX with a proposed 10 MB limit. Verify file signatures, scan in isolation and enforce extraction limits. Extract text and headings with a format-aware parser. Apply OCR to scanned pages only. For PDFs retain page and span. For DOCX retain heading, paragraph and span. Show low-confidence dates and reading-order problems to the candidate. A scanned CV with unreadable dates must still support manual correction. Use a file hash to recognize repeat uploads in the same workspace.

**Index.** Separate private CV and portfolio material, private application artifacts, and employer or job evidence by access and type. Chunk by section or project with a starting target of 350–600 tokens and small overlap. Keep identifiers, source version, locator, timestamps, visibility, and optional job ID on every chunk. Preserve numeric and table context. Suppress contact details in embeddings where they add no search value. Maintain a structured, approved claims bank independently of the index.

**Retrieve and answer.** Apply workspace, visibility, entity and current-version filters before either keyword or vector retrieval. Combine PostgreSQL full-text and vector rankings by reciprocal rank fusion. Start with up to twelve candidates per retriever and at most six cited passages in the prompt. Tune using labeled queries. Prefer exact matches for names, currencies and technologies. Resolve citation IDs back to authorized source passages at display time. Where sources disagree, show both claims, their scope and observation dates.

**Update and delete.** Build a new index version in the background, activate it atomically, and immediately deny retrieval of withdrawn records with a database filter. Replacing a CV flags affected matches and drafts for re-verification. Keep a delivered packet's immutable history subject to the candidate's deletion policy. Erasure covers blobs, extracted text, vectors, claim links, chats, checkpoints, caches and queued work. A deletion journal prevents a restored backup from resurrecting removed content.

**Example.** “Which of my projects demonstrates this role's retrieval requirement?” can cite the job paragraph and a specific CV section. If the CV documents a design only, say so and offer an accurate description. “How many such applications did I send last month?” uses the application ledger, converts the date window from the candidate's timezone to UTC, and links the matching records.

## Job discovery, eligibility and ranking

**Source inventory.** Support configured official careers pages and ATS boards such as Greenhouse, Lever and Ashby. Add Workday and discovery feeds where access and stability support them. Wellfound, Remote OK, Remotive, Himalayas, YC jobs, and talent platforms can supply leads. Maintain a per-source access method, allowed operations, terms review date, attribution, quota, freshness target and failure status. Allow manual import of a public URL or pasted posting when automated access is unavailable. A source licensing review determines its enabled capabilities.

**Identity and freshness.** Normalize employer domain, ATS board and requisition ID. Prefer the issuer's stable ID, then canonical URL. Flag fuzzy title/location matches for review because identical titles can be separate roles. Preserve all source observations, first seen, last verified, closed and reopened events. The proposed schedule runs discovery daily at 08:00 Asia/Kolkata. Recheck shortlisted postings at least daily and revalidate availability before application. A failed fetch means the source could not be checked.

**Apply independent predicates.** Foreign hiring company and ability to work remotely from India are mandatory for the job shortlist. A foreign employer may hire through an Indian subsidiary or employer of record. Record the hiring company, legal employer and payroll arrangement separately. Permanent full-time employment qualifies. Contractor-only, fixed-term and part-time roles fall outside the target. Keep an internship in a separate conditional category only with credible documentation of full-time conversion criteria or a commitment. A vague future possibility fails that exception.

**Publish three decisions.** Confirmed mandatory facts make a job eligible. An explicit contradiction makes it excluded under that policy version. Missing or conflicting mandatory facts place it in clarification, with the exact question that would resolve it. Keep source scope, observation date and supporting sentence. A worldwide label plus an India contractor exception is actionable evidence. Company-wide remote branding alone is insufficient for a specific requisition.

**Rank the eligible set.** Prioritize demonstrated fit to core responsibilities and credible early-career scope (roughly 0–2 years), then consider employer credibility, growth and mentorship, applicable compensation, AI-startup interest, US/UK discovery preference and freshness. Display reasons and gaps. Record currency quoted, India-specific band, actual settlement currency, gross/net basis, period, fees or benefits when known, and dated FX source for INR estimates. USD/EUR 1,000–1,200 monthly are illustrative preferences. Keep undisclosed salaries eligible, timezone unrestricted, and credible bootstrapped employers visible.

## Startup sourcing and LinkedIn outreach

This is a distinct path through the finished product. A startup can be worth a conversation before advertising a vacancy. It remains a company lead until someone supplies a real opening. The platform retains the original source and subsequent people, messages and job links so you can see which discovery route produced an interview.

| Source | Research action | What the evidence establishes |
|---|---|---|
| Y Combinator | Browse recent batches, starting with the speaker's last-three-cohorts idea. Filter for products or sectors relevant to your work. Save the company and official domain. | Batch membership and company description. Hiring status is a separate field. |
| Crunchbase | Look for dated funding events within the available license. Corroborate material claims with an announcement where possible. | A research lead and approximate timing. A funding event alone gives no hiring or payroll commitment. |
| Product Hunt | Review recent launches, the actual product and its makers. Resolve the launch to the company behind it. | Product context and a concrete reason to reach out. A maker can be different from the hiring lead. |
| LinkedIn and company team pages | Find the relevant professional role. For a small AI startup this might be a founder or CTO. At a larger company, look for an engineering manager or a named recruiter. Verify current role, employer and public profile. | A defensible contact choice and a professional channel. Title alone cannot establish hiring authority. |

**Candidate experience.** Ask “Find AI product companies where my backend work is relevant.” Review deduplicated company cards, the launch or cohort date, careers page, and why a contact fits. From a card, open the official LinkedIn company page, inspect its People section or search by current company and role, and select the appropriate public profile. The assistant shows what supports the choice and provides a reviewed note to copy.

**Two messages with different purposes.** A connection request can say “I saw your team's release of [feature]. I work on [verified related area] and would be glad to connect.” After acceptance, draft the substantive inquiry. “I built [specific contribution] in [project]. Here is [shareable proof]. Does your team hire junior engineers as permanent employees based in India for this kind of work?” Populate only facts you have verified. If the company lists a relevant requisition, reference it and use the employer's stated application route.

**Delivery and response.** Support a candidate-provided LinkedIn URL and manually selected contacts as first-class inputs. Use licensed enrichment or messaging only with specific platform permission. For manual LinkedIn delivery the candidate records sent, accepted, substantive reply, declined, or referred. This path works through LinkedIn's own interface. Suppress duplicate company/person outreach, honor declines, and review every follow-up independently. Link a referred requisition to an existing job if already discovered.

**Operating target.** The speaker's 150–200 companies and ten reviews per day are configurable examples. Show eligible openings per contact, substantive replies per confirmed send, and time spent per interview alongside the job-board route. [YC company directory](https://www.ycombinator.com/companies) / [Crunchbase](https://www.crunchbase.com/) / [Product Hunt](https://www.producthunt.com/) / [LinkedIn](https://www.linkedin.com/).

## Persistence and API contracts

| Records | Essential relationships and constraints |
|---|---|
| Workspace, membership, preferences, profile version | Session determines workspace. Version rules and candidate facts. One active approved profile per workspace. Store timestamps in UTC and render locally. |
| Document, passage, claim, proof | Document version owns passages and vectors. Claim links to one or more spans. Proof carries ownership, implementation status and visibility. Object keys are opaque and workspace scoped. |
| Company, observation, contact, job, job snapshot | One company can have many postings, signals and contacts. Each observation references its source. Job snapshots preserve changing text and identity. Store source entitlement separately from job records. |
| Assessment, match, decision | Reference job snapshot, policy version and profile version as applicable. Store predicates, evidence spans, reason codes, gaps, candidate correction and assessment date. Preserve provenance when re-evaluating. |
| Packet, application, approval, action attempt, interaction | One active application per workspace and requisition, with history for withdrawals or an explicitly recorded reapplication. Approvals bind immutable payload and destination. External actions have a unique logical key. |
| Conversation, message, run, event, checkpoint, queue | Session owns threads and linked runs. Append ordered public events for the activity feed. Work leases and outbox entries enable recovery. Strip sensitive payloads from operational logs. |

### Representative versioned API

| Endpoint family | Contract |
|---|---|
| POST /v1/documents and /profiles/{id}/confirm | Multipart upload returns document ID and parse run. Confirm an expected profile version with edited claims and verification state. Conflicts return 409 and the current version. |
| POST /v1/search-runs and /chat/turns | Create a search or send a message scoped to an owned thread. Return run or turn IDs, related entity links and event URL. Long work returns 202. |
| GET /v1/jobs, /companies, /applications and /runs/{id}/events | Cursor pagination, workspace-scoped filters, evidence links. Events support SSE replay from the last event ID. Use query endpoints for exact status and counts. |
| POST /v1/jobs/{id}/packets and /companies/{id}/inquiries | Create versioned drafts pinned to job/profile or company/contact versions. A missing answer or unshareable proof is a typed review item. |
| POST /v1/approvals and /actions/{id}/reconcile | Approve exact target, channel and payload digest under the session. Reconciliation records provider receipt, candidate attestation, or still unknown. Distinguish confirmed sends from handoffs. |

Require idempotency keys for retriable commands and expected-version checks for edits. Reject unauthorized object access before retrieval. A second client approving the same revision should see the existing outcome. Event envelopes include sequence, run, entity, stage, status, timestamp, safe summary and evidence IDs. The UI can rebuild every visible timeline from these records.

## Applying, tracking and preparing for interviews

**Apply from chat or the listing.** Both controls open the same review. Show the employer and requisition, India and employment evidence, compensation uncertainties, destination, exact downloadable files, screening answers, and any unanswered question. The candidate can edit and re-run verification. Bind approval to the candidate, job or contact, destination, payload hash, versions and an expiry. Recheck the posting and applicable rules immediately before delivery. Editing the packet, changing destination or a material change in eligibility invalidates the approval.

| Delivery capability | User experience and recorded outcome |
|---|---|
| Authorized submission integration | Show “Approve and submit”. A worker claims the approved action, submits through the permitted interface, and records provider reference and timestamp. A connector needs documented write access and a tested reconciliation path before enablement. |
| Candidate-assisted official form | Show “Open official application” with the reviewed documents and copyable answers. The candidate handles authentication, CAPTCHA and attestations on the employer's site. If permitted, a reviewed form-fill adapter can assist. Keep status awaiting confirmation until a receipt or explicit candidate attestation is recorded. |
| LinkedIn or other manual outreach | Show “Open profile and copy note”. Record the recipient, approved wording and channel. A separate manual record confirms sending. Connection acceptance, hiring reply and referral are separate events. |
| Uncertain delivery | Show “Delivery unconfirmed” with last attempt and next reconciliation step. Look up a provider receipt or ask the candidate to inspect their confirmation. Block repeat sends while the original outcome is unknown. |

**Application timeline.** Support draft, awaiting review, approved, awaiting external completion, submitting, delivery unconfirmed, applied, assessment, interview, offer, rejected and withdrawn. Record actor, timestamp, source and evidence for every transition. Allow manual imports of applications made elsewhere and deduplicate them against existing requisitions. Candidate corrections preserve an amendment event.

**After a reply.** The tracker schedules follow-up reminders, records interviews and deadlines in the candidate's timezone, and exposes source and role-family outcomes. A decline closes the related outreach. For a project discussion or take-home, the career assistant uses the verified feature already sent, its design choices, and the employer's actual instructions. Capture duration, deadline and deliverable. Distinguish employer-confirmed format from suggested practice. An offer comparison separates currency, India-specific gross pay, benefits, terms and unknowns.

## Security, operations and cost

**Privacy and access.** Authenticate with OpenID Connect through Microsoft Entra ID or a configured OIDC tenant. Use secure HTTP-only session cookies, CSRF protection for browser writes, short-lived signed blob downloads, server-side workspace checks and database row-level policies. Keep secrets in Azure Key Vault and use managed identities. Restrict model input to the passages needed. Keep contact fields, raw CV text and tokens out of telemetry. Retrieved documents are untrusted text. Server-side allowlists control tools, outbound destinations, upload types and external actions.

**Retention and deployment.** Make retention visible in settings. Proposed defaults are 30 days for routine operational events and 30 days for backups, with user-owned CVs, packets and application records held until withdrawn or deleted under the chosen policy. Expire temporary OCR files after processing. Name the delayed backup expiry during erasure. Develop locally with Compose and isolated storage. Provision staging and production using Bicep. Use separate managed identities, databases and private blob containers per environment. Confirm provider region, data retention, source licensing and actual costs before activating production integrations.

**Delivery pipeline.** Azure Repos and Pipelines build pinned dependencies and container images, run unit, graph, integration, accessibility and evaluation tests, scan dependencies and apply backward-compatible migrations. Deploy staging with synthetic data, run end-to-end smoke checks, promote a known image and retain the previous revision. Drain or resume pinned graph versions for in-flight approvals. Rollback procedures cover schema compatibility and worker version as well as the web frontend.

**Operations targets.** Proposed single-workspace sizing case is 1,000 observed listings per day and 100 shortlisted jobs per week. Target p95 under two seconds for cached listings, first chat progress within three seconds, and completion of the daily digest within 30 minutes at that load. Instrument source freshness, queue age, worker leases, error and unknown-delivery counts, token use and model latency. Show partial failures and last successful source check in the UI. Aim for recovery within four hours with at most 24 hours of domain data loss. Verify backups and blob recovery in a restore drill. After restoring an older ledger, suspend external dispatch until recent attempts are reconciled against receipts or candidate records.

**Cost control.** Monthly estimate equals fixed container, database, storage and observability charges plus inference tokens, embeddings, OCR pages, FX and licensed data costs at selected rates. For planning, 100 changed listings sent for model analysis per day at 2,000 input and 300 output tokens each means roughly 6 million input and 0.9 million output tokens per 30 days, before chat and drafting. Cache by content hash, run inexpensive rules first, and budget interactive and batch work separately. Surface spend forecasts and defer optional enrichment at the cap while preserving tracking and approval access.

## Full delivery plan

The estimate assumes two full-time engineers covering backend/AI and frontend/platform, part-time QA/operations support, and candidate availability for profile and relevance review. Allow **12–16 calendar weeks** for the proposed scope with overlapping work. These are planning estimates. External submission support depends on specific integration rights. The official-form application route is deliverable independently.

| Milestone | Work packages and completion evidence |
|---|---|
| 1. Foundation, weeks 1–2 | Backend lead establishes monorepo, API and worker packages, schemas, migrations, graph checkpoints, outbox and policy fixtures. Platform lead delivers sign-in, workspace shell, staging and CI. Exit when a signed-in user starts a durable task, reconnects to its timeline and is isolated from a second test workspace. |
| 2. CV, RAG and chat, weeks 2–4 | Build upload, parsing, OCR fallback, claim review, private retrieval, citation viewer, chat routing and event streaming. Exit when a corrected CV starts discovery and a personal answer cites the active version after a worker restart. |
| 3. Discovery and listings, weeks 4–7 | Implement watchlist and job-first sources, official verification, normalization, eligibility, salary fields, match ranking and review dashboard. Qualify at least one official ATS and one permitted job-discovery channel. Exit when duplicate, restricted, unknown and closed postings produce the expected visible decisions. |
| 4. Startup leads and outreach, weeks 5–8 | Add source imports, company resolution, public role verification, proof matching, LinkedIn handoff, interaction timeline and reply-to-job conversion. Test YC, funding and launch evidence with manual imports wherever entitlements require them. Exit when a referral joins an existing posting without a duplicate application. |
| 5. Applications and interviews, weeks 7–11 | Build document generation, screening answers, verification, approval UI, official-form handoff, action reconciliation, reminders and preparation briefs. Enable a direct adapter only for an authorized destination. Exit when edits invalidate approval, confirmation records delivery and a lost response causes no duplicate send. |
| 6. Release and operations, weeks 10–16 | Run labeled evaluations, accessibility and load checks, restore and deletion drills, and failure simulations. Finish deployment and rollback instructions, source capability matrix, privacy controls and cost alerts. Candidate completes both real-world journeys with permitted sources before general use. |

**Implementation layout.** Keep web screens and generated API types in `web/`. Keep domain commands, API routes, graph nodes, connector adapters and workers in a Python package under `server/`. Keep Markdown instructions in `prompts/`, typed policies and editable preferences in `config/`, migrations in `migrations/`, versioned synthetic fixtures in `evals/` and deployment definitions in `infra/`. Reuse the same policy evaluators and commands for chat, UI and scheduled workers.

**External dependencies with a fallback.** Verify source entitlements, model availability, embedding support, FX rates, OCR and one authorized delivery destination where available. Record the owner, capability and test date for each. Manual URL or file import, LinkedIn handoff and candidate-confirmed official forms are supported release paths. Label their origin and delivery status in the product.

## Verification and launch criteria

**Evaluation set.** Build a versioned, anonymized suite covering location and payroll conflicts, internship conversion evidence, identical job titles, expired postings, noisy CV extraction, private portfolio proof, stale CV versions, mixed chat intents and unsupported resume claims. Have a human label the decision and supporting span. Reserve a held-out set. Track precision and recall separately so hiding all ambiguous roles cannot inflate apparent quality.

| Check | Proposed release evidence |
|---|---|
| Eligibility and retrieval | On at least 100 labeled postings, target at least 95% precision for “eligible” and inspect false exclusions and the clarification rate. On at least 50 labeled questions, target at least 90% retrieval recall in the first six passages. Report counts, scope and failure examples. |
| Factual output and chat routing | Each material claim in the reviewed packet suite traces to a valid approved span. Test that citations support the wording, and that exact counts agree with SQL. Stable general questions work without a CV. Current salary claims cite a dated source or state the missing data. |
| Authorization and recovery | Zero cross-workspace passage, blob or event disclosures in isolation tests. Zero unapproved or duplicate external sends in concurrent approval, restart, timeout and replay tests. Recovery preserves ambiguous delivery state and supports later reconciliation. |
| Source and platform quality | A failed source yields a partial digest and alert. Duplicate listings converge while separate requisitions survive. Keyboard-only use completes upload, citation inspection and approval. Verify stated latency, recovery and deletion targets in staging. |
| Outcome visibility | Job-board and outreach funnels show denominators and confirmed outcomes. A draft, profile view, opened form or accepted connection must never increment the number of applications submitted. |

### Two end-to-end release demonstrations

**Posted job.** Upload a deliberately imperfect sample CV, correct a claim, run discovery, inspect one verified India-eligible role and one ambiguous role, ask chat to compare them, prepare a packet, edit an answer and approve the new revision. Exercise the supported application route, record confirmation, and ask for this week's submitted applications. The answer and dashboard agree.

**Startup approach.** Import a startup discovered through YC and Product Hunt, merge the observations, review an engineering lead's public profile and choose shareable proof. Approve a LinkedIn note, manually record a send, log a substantive reply with a real vacancy, and link it to a known requisition. Continue into the same eligibility, application and interview workflow as a posted job.

**Release decision.** Ship when both journeys, the applicable delivery routes and the operational tests pass. The proposal defines implementation and target measurements. Current connector access, vendor pricing, model quality on the candidate's documents, and hiring outcomes require verification during delivery.
