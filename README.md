# Meridian

Meridian helps candidates in India find international remote roles and decide which ones are worth applying to. It keeps the employer’s hiring terms, the supporting passages from your CV, and the application you reviewed together. You can start from an opening, research a startup before it posts a role, or ask the assistant to find evidence for a specific question.

## Run locally

Install Git, Python 3.13 and Node.js 22.12 or newer. The default installation uses SQLite and local file storage. You can try CV review, employer-board discovery and evidence retrieval before adding model credentials.

**Windows PowerShell**

```powershell
git clone https://github.com/Mano05github/meridian-career-workspace.git
cd meridian-career-workspace
.\start.ps1 -Install
```

On later starts, run `.\start.ps1`. Open the workspace and create the first administrator account. Each install starts with an empty candidate workspace. [Open Meridian locally](http://127.0.0.1:4180)

**macOS or Linux**

```bash
git clone https://github.com/Mano05github/meridian-career-workspace.git
cd meridian-career-workspace
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r server/requirements.txt
npm --prefix web ci
npm --prefix web run build
python -m uvicorn server.api:app --host 127.0.0.1 --port 4180
```

Local accounts, CVs, application documents and encrypted model settings live under `.meridian/`. The directory persists between restarts and is excluded from Git.

## Architecture

```mermaid
flowchart LR
    UI["React + TypeScript workspace"] --> API["FastAPI"]
    API --> DB[("SQLite or PostgreSQL")]
    DB <--> Worker["LangGraph worker"]
    Worker --> Sources["Employer boards and startup sources"]
    Worker --> Models["Configured chat and embedding deployments"]
    API --> Files["Private files or Azure Blob Storage"]
    Worker --> Files
```

The API records each request as a job when it needs background work. Workers claim jobs, checkpoint completed steps and publish progress to Activity. Seven agent roles handle chat, CV curation, research, employment terms, matching, writing and verification. A run keeps the model assignments and skill versions it started with.

| Directory | Contents |
| --- | --- |
| [web/src/live](web/src/live) | Candidate workspace and administrator Settings |
| [server](server) | API, agents, retrieval, connectors, scheduler and application delivery |
| [skills](skills) | Agent instructions and reusable evidence, compensation and outreach skills |
| [tests](tests) and [evals](evals) | Integration tests and labeled retrieval and eligibility examples |
| [infra](infra) | Azure Container Apps deployment template |

The [implementation plan](meridian_implementation_plan.md) covers workflow and design decisions. The [technical design PDF](output/pdf/international_remote_career_platform_technical_design.pdf) includes the architecture and workflow diagrams.

## First search

1. Open Workspace > Settings > Add deployment. Choose Azure v1, dated Azure OpenAI or OpenAI-compatible. Enter the base endpoint, deployment name or model ID, and API key. The dated Azure adapter also requires the API version supplied by your account. Managed identity is available on Azure.
2. Save the draft and test the connection. Select **Assign deployment → All AI tasks** to use the same tested model for chat and every specialist agent. This replaces previous per-task assignments. You can override an individual task later. The all-tasks option requires a successful structured JSON test. For semantic retrieval, add and test an embedding deployment and assign it to embeddings. Existing runs retain their model manifest.
3. Open Assistant and upload a searchable PDF, DOCX or UTF-8 text CV. Review the passages, correct claims and explicitly mark examples suitable for outreach. Confirming a CV uploaded through Assistant starts discovery. The Profile & CV upload is available for profile-only intake.
4. Jobs > Employer boards starts with the public Figma Greenhouse board and ElevenLabs Ashby board. Edit your sources before searching if desired. Greenhouse, Lever and Ashby are supported. Each fresh workspace begins with zero listings and applications. Manual import stores the supplied employer text, country and official URL.
5. Read the eligibility evidence and requirements on a job, then prepare a packet. Review the actual downloadable documents and screening answers before approving. Open the employer form, complete it and record your confirmation. The optional authorized relay has a separate explicit submit action.
6. For company-first research, add a YC company, Crunchbase funding observation, Product Hunt launch or referral in Companies. CSV accepts name, url and signal plus optional origin, contact_name and contact_url. Review the two outreach drafts, open the professional profile and record what you actually sent. Link a referred opening back to the company.
7. Profile & CV controls the daily schedule in India time. Today shows reminders and outstanding reviews. Activity shows stage transitions, failures, cancellations and retry controls.

Search, document review, policy checks, ledger queries and manual handoff work locally before a model is configured. Open-ended chat and model-backed interpretation use the tested assignments. The local fallback retrieves exact passages and builds a packet from approved claims. OCR on scanned PDF pages requires pdftoppm and tesseract on PATH; the supplied container includes both.

With a permitted Product Hunt API account, set MERIDIAN_PRODUCTHUNT_TOKEN on the API and worker to enable recent launch discovery in Companies and in scheduled searches. Each run imports up to twenty signals and queues research for up to ten new companies. YC and Crunchbase support source-linked entries and licensed CSV exports.

## Model administration

Keys are write-only. A local installation uses a Fernet-encrypted secret reference and a private machine-local key file. Protect the entire private directory and backups. Set MERIDIAN_VAULT_URL on Azure to store versioned secrets in Key Vault through managed identity. Changing an endpoint or provider requires a new credential. The default model host registry covers api.openai.com and recognized Azure inference domains. Set MERIDIAN_MODEL_HOSTS to a comma-separated list of additional trusted HTTPS hostnames before adding a compatible provider. Registered base URLs and deployment revisions remain visible to admins.

Activate a previously tested revision again to roll back an assignment. Replacing an embeddings deployment builds a workspace-specific generation. Until all current claims are indexed, retrieval continues using the previous compatible generation or lexical retrieval. A CV revision makes superseded evidence ineligible immediately. Meridian records token totals supplied by the provider. It imposes no monthly quota, including on previously configured deployments. Historical totals can include earlier estimates.

Use **Delete** on a deployment card to remove that revision from Meridian and clear its assignments. The confirmation names the affected assignments. Removing the model behind a live CV index switches that workspace to lexical retrieval until a replacement index is ready. A revision used by unfinished or retryable work is retained privately for that work and cleaned up after its final dependency clears. Deletion applies locally to Meridian's registry; provider deployments and external vault secrets are managed at the provider.

Use Settings > Candidate access to create a one-time invitation. Candidate accounts have their own data and cannot access model credentials, assignments or admin audit. Erase workspace data removes access to private records and queues removal of their blobs. It retains the account and installation-level settings.

## Runtime and deployment

- API and static frontend: python -m uvicorn server.api:app. The default local service also runs the scheduler and two leased worker lanes. Set MERIDIAN_INLINE_WORKER=0 and run python -m server.worker as a separate identity to isolate work.
- Persistence: DATABASE_URL defaults to SQLite in MERIDIAN_DATA. PostgreSQL accepts a SQLAlchemy postgresql+psycopg URL. Enable the vector extension and allow its initial schema setup. PostgreSQL uses native text and vector search; SQLite uses BM25 and exact cosine search. Both combine ranked results with reciprocal rank fusion.
- Local containers: set MERIDIAN_DB_PASSWORD to a URL-safe random password and MERIDIAN_BOOTSTRAP_TOKEN to a separate random value. Run docker compose up --build. Enter the setup token in the browser on first registration. The app port is bound to loopback.
- Hosted identity: set MERIDIAN_PUBLIC_URL to the canonical HTTPS origin, MERIDIAN_BOOTSTRAP_TOKEN for initialization, and MERIDIAN_SESSION_SECRET to a stable random secret. For SSO configure MERIDIAN_OIDC_DISCOVERY, MERIDIAN_OIDC_CLIENT_ID, MERIDIAN_OIDC_CLIENT_SECRET, MERIDIAN_OIDC_USERS and MERIDIAN_OIDC_ADMINS. The last two contain explicitly assigned subject identifiers for that issuer. Register the callback at /api/sso/callback.
- Azure storage: set MERIDIAN_BLOB_URL and MERIDIAN_CONTAINER to an existing private container. Give the API and worker narrowly scoped Blob data access. Give the API permission to create/read credential versions and the worker permission to read them. If using identity-authenticated inference, grant each relevant identity inference access.
- Azure Container Apps: infra/app.bicep deploys the API and worker into an existing environment with operator-provided PostgreSQL URLs, ACR image, managed identities, Blob Storage and Vault. Grant the identities AcrPull. Configure private network access to those dependencies and configure managed database backups separately. Deliver schema-compatible images together. Azure Pipelines runs tests and builds the deployable image.
- API discovery: /docs provides OpenAPI operations. /api/health is the health endpoint. /api/events streams authenticated, owner-scoped progress and supports Last-Event-ID. The frontend also polls on reconnect. JSON writes send X-Meridian-Request: 1; retriable commands additionally send Idempotency-Key.

## Controlled employer delivery

Manual official-form handoff works for every reviewed opening with a valid URL. A provider-specific submission requires an employer-authorized relay that implements these contracts. A read-only ATS board key cannot enable writes.

Set MERIDIAN_DELIVERY_ADAPTERS to an operator-authored JSON mapping from the exact issuer (for example greenhouse/yourboard) to base_url and token_env. Set the named token only on the dispatcher process. The API needs the mapping to offer the appropriate button. Run python -m server.delivery separately, or enable MERIDIAN_INLINE_DISPATCHER=1 in a private local test. The default has no submission adapters.

The dispatcher PUTs /deliveries/{action_id} with an Idempotency-Key, expected digest, destination, requisition, answers and reviewed PDF bytes. The relay must deduplicate that ID and expose a GET at the same URL. Accepted outcomes return action_id, status equal to accepted and a receipt. Uncertain delivery stops repeat sends. Reconcile performs a lookup. The operator must qualify the real adapter and its authorization with the intended employer before enabling it. LinkedIn contacts use manual handoff.

## Recovery and verification

From the repository root, use the Python environment created during setup.

```bash
python -m unittest discover -s tests -v
python -m evals.measure evals/smoke.jsonl
npm --prefix web run build
```

- A failed source leaves its postings intact. Inspect Activity, correct the source or model configuration and retry. Successful durable graph steps can be resumed after an expired lease. Partial discovery retries the source collection.
- A failed deployment probe does not change bindings. Fix the endpoint, deployment, key or API version and test a new revision. The audit identifies the acting account and changed assignment.
- Local offline backup: stop Meridian and run python -m server.ops backup .meridian PATH_TO_NEW_ARCHIVE. Store the archive on encrypted private storage. Restore with python -m server.ops restore ARCHIVE NEW_DIRECTORY CURRENT_PRIVATE_DIRECTORY. Later local erasure markers are reapplied and sessions invalidated. Review external receipts before enabling dispatch. Use managed PostgreSQL PITR, Blob recovery and a separately retained erasure journal for cloud restores.
- Tests: python -m unittest discover -s tests -v. Use npm run build in web/ for TypeScript validation and the production bundle. Model and external delivery fixtures use synthetic values. Never use the test suite against a live workspace.
- Run `python -m evals.measure evals/smoke.jsonl` to check eligibility classification and lexical evidence retrieval against the included synthetic examples. The file also shows the format for a larger, privately labeled collection of postings and questions. Add `--release` to apply the sample-size and quality thresholds to that collection.
- The seven roles and three shared skills live in skills/. Their manifest is validated at load, and its hash is captured on each run. Keep a compatible worker available when changing skill or graph versions.

The exact third-party robot asset is not bundled. The frontend contains a locally authored 3D character and the three reference actions, plus a static poster. Live model quality, hosted identity, cloud restore objectives and real employer writes require the intended deployment accounts and a staging acceptance run.
