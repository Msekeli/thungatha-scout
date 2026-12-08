# Thungatha Scout — Technical Approach

**Status:** Current v1 implementation baseline  
**Updated:** 3 November 2026

## 1. Product model

Scout is an unattended employer-sourced vacancy ingestion and publishing system supporting Thungatha. The administrator manually adds companies they have already researched and chosen to include, together with their official careers/ATS URLs. Registration immediately makes the company and its sources available for extraction.

Routine human approval of every vacancy is not part of the operating model. Human attention is reserved for exceptions and administrative control.

Greenhouse remains the reference adapter; Lever and Teamtailor work is retained. The next adapter sequence is Workable, then Workday, followed by an employer-specific SAP SuccessFactors investigation. Vacancy ingestion and publication scope is South Africa-wide under the strict recognised-populated-place rule. Scout is not a public job-search frontend and has no recruiter self-service.

## 2. Deployment architecture

| Component            | Technology                                                    | Hosting                                                              |
| -------------------- | ------------------------------------------------------------- | -------------------------------------------------------------------- |
| Admin UI             | React, TypeScript, Vite, Tailwind CSS v3                      | Vercel (first deployment)                                            |
| Backend API          | FastAPI (Python)                                              | Heroku (Python build path)                                           |
| Extraction worker    | Existing manual API-triggered workflow; Crawlee where enabled | Same backend runtime initially; automated worker scheduling deferred |
| Operational database | PostgreSQL via Supabase                                       | Dedicated Scout Supabase project                                     |
| Public destination   | Existing Thungatha Supabase/PostgreSQL                        | Existing Thungatha project                                           |

Heroku is the selected initial FastAPI backend host and Vercel is the frontend host. Deploy the backend through Heroku's Python build path; Docker is not required for the first deployment. The first release uses the existing manual retrieval workflow. Automated scheduling and hosted crawler-worker execution are deferred until after hosting. Keep Crawlee provider-neutral and keep the core application independent of Heroku-specific APIs. Reconsider Zyte only if a later worker deployment need justifies it. Do not share Scout's operational schema/database with Thungatha or use MongoDB/Azure Table Storage in v1.

The backend owns business rules and all privileged database writes. The React client uses Supabase Auth and calls protected backend endpoints. V1 permits only the administrator's explicitly configured email address; public registration is disabled. The backend independently validates Supabase access tokens and checks the authenticated email against a server-side allowlist on every protected operation. Frontend route guards are not a security boundary. The browser may contain only the Supabase URL and publishable/anon key, never a service-role key. Keep the allowlisted email in environment configuration, not source code. Use separate credentials for Scout and Thungatha.

## 3. Data ownership

**Scout project owns:**

- Employers and their manually registered company details.
- Employer sources and adapter configuration.
- Retrieved vacancy observations and normalized source descriptions/provenance.
- AI-cleaned vacancy descriptions stored separately from original source content.
- Meaningful vacancy versions and content hashes.
- Extraction runs, diagnostics and source health.
- Quality outcomes, exceptions, admin corrections and audit events.
- Publication attempts, idempotency keys and sync state.

**Thungatha project owns:**

- The clean employer/vacancy records needed by the public product.
- Public visibility and application-facing lifecycle.

Never copy raw ATS payloads, rejected records, unresolved records or full extraction history into Thungatha. Publish only the approved-by-policy, quality-gate-passing projection. Scout retains provenance and its own publication ledger.

## 4. Employer onboarding

1. Admin manually adds a company and supplies its official careers/ATS URL.
2. Backend normalises the URL and detects a configured registry adapter.
3. If detection is uncertain, admin can choose or override the platform.
4. Adapter inspection returns metadata, identifiers, test outcome and sample vacancies.
5. Backend registers the company and source directly. Both are immediately included in extraction batches.

One employer can have multiple sources. Adding another source must not create a duplicate employer. Employer-specific board tokens and Workday tenant/site values live in source configuration, not adapter code.

## 5. Adapter contract

A small adapter interface covers:

- URL recognition and parsing.
- Source configuration validation.
- Employer/board metadata inspection.
- Paginated vacancy retrieval.
- Individual job detail retrieval where required.

Adapters own HTTP transport, platform parsing and pagination. They do not own quality policy, duplicate decisions, exception resolution or publishing.

Explicit outcomes: success with results, success empty, not found, blocked, rate-limited, timeout/transient, malformed and partial/incomplete.

The shared implementation boundary lives in `scout.vacancy_ingestion.adapters.ats_adapter_contracts`:

- `ATSAdapter` defines configuration-based retrieval and adapter cleanup.
- `ATSAdapterResult` carries the outcome, completeness and normalized vacancies.
- `NormalizedVacancy` carries provider-independent identity, content, location,
  department, application URL, timestamps and the retained raw provider payload.

`SourceExtractionService` selects an adapter factory using the source's
`adapter_key`, records the extraction run, and hands normalized vacancies to the
shared persistence layer. Provider-specific HTTP and field mapping remain inside
the corresponding `ats_adapters/<provider>_adapter/` package. Unexpected adapter
exceptions are recorded as failed extraction outcomes; they are not treated as an
empty board. Adding another provider should require an adapter implementation and
factory registration, not a new persistence path.

### Greenhouse

Use the documented public Job Board API for a known board token:

- `GET /v1/boards/{board_token}`
- `GET /v1/boards/{board_token}/jobs?content=true`

This is board-specific, not a global customer directory. Validate response shape and pagination. Missing logo is not a blocker.

### Workable

Use Workable's documented public endpoint `GET https://www.workable.com/api/accounts/{slug}?details=true`; follow its redirect to the public widget route with a strict redirect bound. This is not the authenticated customer SPI API. Keep the slug in employer/source configuration. Validate list completeness, description/location fields, stable IDs, rate limits, redirects and exact apply URLs against LekkeSlaap, Electrum and GoTyme Bank before production use. Do not assume the endpoint is stable solely because it returns HTTP 200.

### Workday

Implementation priority 2 after Workable. Use observed public careers-site CXS JSON behavior, acknowledging it is undocumented and not guaranteed. Parse host, tenant and site separately. For `https://myhcm.wd3.myworkdayjobs.com/digioutsource`:

- host: `myhcm.wd3.myworkdayjobs.com`
- tenant: `myhcm`
- site: `digioutsource`

Common listing route: `https://{host}/wday/cxs/{tenant}/{site}/jobs`. Validate each tenant. Test DigiOutsource, Old Mutual and Pick n Pay before claiming broad compatibility. HTTP 200 alone is not a successful source test.

### Lever

The registry records the public postings endpoint `https://api.lever.co/v0/postings/{slug}?mode=json` as a candidate. Verify board discovery, response completeness, pagination behavior, rate limits and representative employer records before approving the adapter.

### Breezy HR

The registry currently has no verified retrieval endpoint or configuration schema. Investigate official developer documentation and actual hosted career portals/widgets first. Implement only after the retrieval contract, access constraints and employer linkage are evidenced.

### Ashby

The registry currently has a candidate slug configuration but no verified endpoint. Establish the public job-board retrieval contract and response shape from official documentation and live employer evidence before implementation.

`placement_partner` is separately catalogued for recruitment/staffing sources. It is not part of the direct-employer ATS adapter set and must remain a separate ingestion path.

## 6. Extraction, post-extraction and publication pipeline

The workflows have separate ownership. Onboarding and initial extraction remain unchanged; recurring extraction is not a replacement for them.

### Recurring extraction

The existing manual trigger starts recurring extraction for registered sources using their saved configuration. It retrieves and normalizes vacancies, validates source-scoped identity, applies the shared freshness policy and strict South African populated-place gate before persistence, and inserts eligible new identities only. It skips existing identities without updating their stored content. It does not run AI cleaning, operate the cleanup queue or publish directly.

### Post-extraction cleaning

Post-extraction is a separate Scout-database workflow. It performs a deterministic backfill over the existing stored population, then processes new, unclassified or otherwise eligible work incrementally. It uses the same geographic policy as ingestion to classify legacy records, applies the stored-population 35-day cleanup classification, and sends every eligible vacancy requiring cleaning through AI. Successful cleaning is reused only when both the relevant normalized-content fingerprint and prompt/schema version match.

Preserve original normalized source content and provenance separately from the AI-cleaned description. Do not retain full HTML snapshots by default. A cleaning failure remains a cleaning failure and does not undo extraction.

### Deterministic publication

Publication remains a separate downstream responsibility. Only records passing deterministic quality and geographic publication gates may be sent idempotently to Thungatha. A vacancy needs a stable source-scoped identity, meaningful title and description, employer identity, a recognised South African populated-place location, a usable application destination, valid content/schema/URLs, acceptable freshness/lifecycle state and no unresolved high-confidence duplicate. Explicit remote, country-only, province-only, international, missing and ambiguous locations do not pass the geographic gate. Hard failures are suppressed with a reason; uncertain cases remain in the appropriate review/exception path. AI cannot approve or publish a vacancy. General AI-assisted extraction/classification remains selective, while the dedicated post-extraction cleaning workflow mandates AI cleaning for every eligible vacancy requiring cleaning. Whether successful AI cleaning is a hard precondition for publication remains unresolved and must not be inferred from this architecture summary.

```text
Registered sources
       |
       v
Recurring extraction (manual now; scheduled after hosting/acceptance)
       |
       v
Freshness + geographic admission -> insert eligible new identities
       |
       v
Stored Scout vacancy population
       |
       v
Post-extraction deterministic classification/backfill
       |
       v
Mandatory AI cleaning for eligible records requiring cleaning
       |
       v
Deterministic publication gate (separate)
       |
       v
Thungatha
```

## 7. Versioning and lifecycle

- Match source-level vacancies by `(source_id, external_job_id)`.
- Normalise HTML/whitespace and hash meaningful fields with SHA-256.
- Unchanged records update last-seen metadata without creating a new version.
- The target versioning policy creates a version when a separately authorized update path persists material changed content; uncertain or potentially harmful changes are re-evaluated while preserving the last published version. The current recurring-extraction workflow is explicitly insert-only and skips existing identities without updating content or creating changed-content versions.
- Failed/partial extraction never implies vacancy removal or expiry.
- Only sufficiently complete successful inventories can support missing-vacancy reconciliation.
- Do not cross-employer deduplicate on title alone.
- Archive employers/sources and preserve audit/history; avoid destructive cascading deletes.

## 8. Exception management

The admin UI provides an Exceptions queue rather than a mandatory approval queue. It shows the reason, evidence, employer/source, extracted content, application link, prior version and suggested corrective action. Admin can correct permitted fields, reject/suppress, retry, or resolve the exception. Every action is audited.

Admin can also reject/unpublish a published vacancy, pause/resume a source, edit employer/source metadata, and archive records. These controls do not require routine intervention in successful runs.

## 9. Scheduling and resilience

The target recurring-extraction schedule is two starts per day, 12 hours apart: 06:00 and 18:00 in `Africa/Johannesburg`. Scheduling remains deferred until the application is hosted and the scheduler/worker is implemented, tested and explicitly accepted. The future scheduler must invoke the same recurring-extraction workflow as the existing manual button. Each run has a maximum duration of one hour, not a target runtime; exit when work completes, prevent overlap with a durable lock/lease, and use bounded per-source timeouts, retries and backoff. This schedule does not itself schedule post-extraction cleaning. Persist progress and outcomes honestly; failed/partial runs must not be treated as complete inventories or expire vacancies.

Publishing is idempotent and retryable. Keep a Scout-side publication ledger and reconcile destination state without copying operational history.

## 10. Storage discipline and cost

Scout stores structured operational records and meaningful versions. Do not retain full HTML/page snapshots by default. If raw evidence is required for a specific diagnostic/audit reason, retain it with a bounded policy and size limits. Avoid duplicate versions and unnecessary AI calls.

Supabase Free can support development/low-volume evaluation subject to current limits, inactivity pausing, backup and availability constraints. It is not automatically a production SLA. Decide on paid database/hosting before relying on uninterrupted production operation. The exhausted Azure for Students credit is not a basis for assuming Azure resources are free. No paid resource or subscription upgrade without explicit approval.

## 11. Security

- Private admin authentication and backend authorization.
- Separate Scout and Thungatha project credentials.
- No service-role key in browser bundles.
- Validate external/AI data at boundaries.
- Bound requests, payload sizes, retries, scheduled workloads and logs.
- Never bypass source access restrictions, quotas or terms.
- Redact secrets and unnecessary personal data from diagnostics.

## 12. Verification

Unit tests cover URL parsing, adapters, config validation, normalisation, hashing, duplicate handling, quality gates, state transitions and idempotency. Contract tests use recorded ATS fixtures. PostgreSQL integration tests cover schema constraints and persistence. Live smoke tests for every registry ATS adapter are separately recorded. Greenhouse is the reference end-to-end flow; Workday, Lever, Breezy HR and Ashby require representative live validation.

Critical safety tests:

- Missing application URL cannot auto-publish.
- Country-only, province-only, remote, international, missing or ambiguous locations cannot pass the South African populated-place ingestion gate.
- Duplicate candidates are held/suppressed correctly.
- Failed/partial extraction cannot expire vacancies.
- Unchanged content does not create a new version.
- Unqualified or exception records never publish.
- Publishing retry does not duplicate destination records.
- Scout-only operational data never leaks into Thungatha.

## 13. Locked project setup — 3 November 2026

- Backend HTTP framework: **FastAPI**, with Pydantic settings and Uvicorn for local development. Scheduled/background processing remains separately executable and provider-portable.
- Frontend: **React + TypeScript + Vite + Tailwind CSS v3**.
- Admin authentication: **Supabase Auth**, restricted to one configured administrator email. Disable public sign-up/registration. Backend validates Supabase JWTs and enforces the email allowlist for every protected operation.
- Keep the admin email allowlist in server-side environment configuration. The browser receives only the Supabase URL and publishable/anon key; never expose a service-role key.
- Initial PostgreSQL persistence uses **Psycopg 3 with explicit SQL**, not an ORM. Versioned SQL files under `backend/database-migrations/` are applied by the small in-repository migration runner, which records SHA-256 checksums and serializes concurrent runs with a transaction-scoped advisory lock. Do not add SQLAlchemy/Alembic without a demonstrated need.
- Supabase Transaction Pooler connections use TLS, a bounded connection timeout and `prepare_threshold=None` to avoid session-level prepared-statement assumptions. The backend opens direct connections per operation; no connection-pool framework is introduced for the current low-volume admin workload.
- Hosting is deliberately deferred until the application is implemented and its local functionality is verified. Keep the FastAPI backend and scheduled/background processing provider-portable. Select a provider only after evaluating the completed workload, dependencies, scheduling, reliability, deployment effort and total cost.
- No hosting provider, paid service, deployment or external resource is approved by this setup decision.

## Architecture quality and maintainability standards

- Every handwritten application source-code file across both backend and frontend must remain at 100 physical lines or fewer.
- Directory and file names must communicate domain responsibility using descriptive kebab-case (frontend) and snake_case (backend Python) conventions.
- Monolithic containers are prohibited; UI pages compose focused presentation components, custom feature hooks, resource-specific API clients, and modular stylesheets.
- Quality gates are enforced by `scripts/check-file-line-limits.py` and `scripts/check-naming-conventions.py`.

## Current operating model override — 9 November 2026

The company/source approval workflow described elsewhere in this document is obsolete.

1. Company and source registration has no approval, verification, evidence, or permission states.
2. Greenhouse and Lever are URL-detected adapters. A pasted supported ATS board URL must be sufficient to derive board configuration and register the source, including employers absent from the static employer registry.
3. Employer location is metadata only. Vacancy eligibility is decided from the vacancy's own location.
4. South Africa is the default and publication scope. Export queries must explicitly filter South African vacancy locations; they must not treat south_africa as equivalent to all.
5. Admin actions are limited to permanent company deletion and vacancy archiving. Source previews and extraction history remain operational diagnostics.
6. Keep the architecture adapter-based and shared. New employers on an existing ATS require configuration, not new adapter code.

## 13. Careers-page crawler and platform routing — 11 November 2026 (superseded 12 November 2026)

Crawlee for Python is the default bounded HTTP-first crawler for employer careers-page discovery, redirect/link inspection, ATS fingerprinting and generic public HTML/JSON extraction. It is complementary to ATS adapters, not a replacement. When a known ATS is detected, route the source to its existing adapter. Do not scrape the same board through a parallel generic pipeline.

Use Playwright only when inspection proves that browser execution is required; inspect public network requests first and prefer a stable, permitted JSON/feed endpoint. The crawler records requested/final/canonical URLs, content type, source fingerprint evidence, public job links, crawl timestamps, completeness and explicit outcomes. Bound domain depth, page count, response size, concurrency, timeouts and retries. Respect robots.txt, site terms, access controls and rate limits. Do not bypass login walls, CAPTCHAs or other restrictions.

Crawl observations and vacancies flow through the existing Scout backend and PostgreSQL repositories, normalized vacancy contract, source-scoped identity, quality/lifecycle pipeline and publication ledger. The crawler never writes directly to Thungatha and does not introduce another database. Failed or partial crawls cannot imply vacancy expiry. Full HTML snapshots are not retained by default.

Scrapy Cloud (Zyte) is a candidate managed runner through the GitHub Student Developer Pack, subject to verification of the current offer and limits. Spiders must run locally; keep scheduling and deployment configuration portable. Do not enable recurring hosted workloads or paid usage until eligibility, quotas and cost are confirmed.

The current adapter sequence is Workable, then Workday. SAP SuccessFactors follows as an employer-specific investigation using Crawlee HTTP-first inspection of Sanlam and Capitec Bank's current official careers sites. A shared SuccessFactors adapter is justified only if multiple employers expose a stable, permitted common retrieval pattern; otherwise retain generic Crawlee retrieval with explicit employer-specific source profiles. Do not rely on the retiring legacy RSS/XML response. Other platform leads remain in `docs/ATS-PLATFORM-RESEARCH.md`.

## 14. Crawlee and AI enrichment architecture — 12 November 2026

The user-approved crawler framework is **Crawlee for Python**, superseding the previous Scrapy proposal. Crawlee runs inside Scout's separately executable worker; it is not a new microservice or a commitment to Apify hosting.

### Crawling responsibilities

- HTTP-first bounded retrieval for official employer careers pages, redirects, relevant links, public HTML/JSON and platform fingerprints.
- Playwright browser crawling only when evidence demonstrates that normal HTTP retrieval and a permitted public endpoint are insufficient.
- Configurable domain/depth/request/concurrency/response-size/time limits, bounded retries and explicit crawl outcomes.
- Respect robots.txt, applicable terms, access controls and rate limits. Do not bypass login walls, CAPTCHAs or blocks.
- Known ATS sources route to the existing adapter selected from the registry. Never retrieve a known board twice through both an ATS adapter and generic crawler.
- Generic extraction is restricted to public non-standard career pages without a suitable existing adapter.
- Crawl observations enter existing Scout application services, PostgreSQL persistence, normalized vacancy contract, quality/lifecycle pipeline and publication ledger. No second database or direct Thungatha writes.

### AI provider responsibilities

Ollama is the default local inference runtime during development and testing. Qwen 3.5 4B is the initial local model candidate; validate extraction quality, schema adherence, latency and resource use. Use Gemini and Groq occasionally during development to compare results and test hosted integration. For hosted workloads, Gemini and Groq are the intended provider implementations behind one small interface, with configurable primary/fallback routing. Deterministic extraction and normalization run first. AI is reserved for difficult description structuring or genuinely ambiguous extraction/classification.

Configure one primary provider and optional fallback. Do not call both providers for every record. Cache validated results by input/content hash and prompt/schema version. Bound input characters, output tokens, timeouts and retries. Validate structured responses; preserve source content and send unresolved/low-confidence cases to existing exception handling.

Camber is a separate cloud coding agent/workspace for development assistance, PostgreSQL/crawler-result analysis, extraction experiments and long-running development jobs. It is not an inference provider or Scout runtime dependency. Verify its MCP/tool interfaces and data handling before connecting development databases. AI is not authoritative for vacancy identity, lifecycle, quality-gate overrides or publishing. API keys are server-side secrets. AI and crawler remain disabled by default until local configuration and smoke tests are completed. Student/free access does not imply unlimited API quota or free production usage; verify Gemini API tier, model limits and data terms.

### Dependencies and configuration

Backend optional dependency groups:

- `crawler`: Crawlee with its Playwright integration.
- `ai`: Google GenAI SDK and Groq SDK.
- `dev`: existing pytest and Ruff tooling.

Install the full local development set from `backend/` with `python -m pip install -e ".[dev,crawler,ai]"`. Copy/update the local `.env` from `.env.example`; never commit `.env` or API keys. Model identifiers are configured explicitly rather than silently assumed by code. Keep all runtime limits configurable and validated by Pydantic settings.

Detailed routing, investigation waves and acceptance criteria live in `docs/CAREER-PAGE-CRAWLER-IMPLEMENTATION.md`. No Apify hosting, paid AI plan, paid crawler execution or recurring cloud workload is approved by this architecture decision.

## 15. Current ATS adapter sequence — 12 November 2026

1. **Workable:** implement the public widget client behind the common adapter contract; the documented public endpoint still requires live employer-board validation.
2. **Workday:** implement the public CXS client after Workable; parse host, tenant and site from each employer's official careers URL and validate listing/detail completeness.
3. **SAP SuccessFactors:** investigate Sanlam and Capitec Bank individually with Crawlee. Inspect public HTML, structured data, sitemaps, embedded data and network requests. Use Playwright only when the HTTP response is insufficient and browser access is permitted. Keep per-employer retrieval configuration outside adapter code. Generalise only after common behavior is demonstrated.

All three must preserve provenance, completeness and explicit partial/blocked outcomes. No failed or partial retrieval may imply vacancy expiry. Existing adapters and the shared Scout ingestion pipeline remain unchanged.

## 16. First-class AI integration across Thungatha and Scout — 20 November 2026

The product direction is to make AI a meaningful capability in both applications. This section expands the 12 November AI enrichment boundary; it does not mean the features are already implemented or enabled. The source of truth contains the full dated decision and responsibility matrix.

### Technology responsibilities

- **Google Gemini:** primary hosted AI provider. Thungatha uses it for CV-to-vacancy fit analysis, CV improvement and career assistance. Scout uses it for difficult careers-page extraction, job-description structuring, vacancy classification and ambiguous-data resolution.
- **Groq:** alternative hosted provider and optional fallback for supported Thungatha and Scout AI tasks. It is not called for every request; configure provider priority and failover behavior.
- **Ollama:** local inference runtime for development and testing, not a hosted provider.
- **Qwen 3.5 4B:** initial local model candidate to run through Ollama for testing Thungatha workflows and Scout extraction, structured JSON and classification. Validate its actual quality and resource use on the development machine before relying on it.
- **Camber:** candidate cloud agent/workspace and compute environment. Its proposed Scout role is to assist company/job discovery and crawler work by analysing crawl results, testing extraction workflows and processing datasets. It is not assumed to be a Gemini/Groq-compatible model API. Verify interfaces, model access, data handling, quotas, retention and costs before integration.

### Scout runtime flow

1. Crawlee or a configured ATS adapter retrieves public source content and records provenance.
2. Deterministic parsers and normalizers process content first.
3. A task router invokes AI only when the content is difficult to extract, structure or classify, or when deterministic confidence is insufficient.
4. The configured primary provider generates schema-constrained candidate data. A fallback provider is used only for configured retryable failures.
5. Application code validates the response, checks evidence and confidence, and either accepts candidate fields for downstream deterministic validation or routes the case to existing exception handling.
6. The existing quality, deduplication, lifecycle and publication pipeline remains authoritative.

Camber-assisted analysis is a separate bounded discovery/engineering workflow. It must hand validated findings back through Scout's existing contracts; it must not create a second crawler pipeline, independent source of truth or direct Thungatha writer.

### Thungatha runtime flow

AI features are exposed as explicit user-facing workflows: job-fit analysis against a selected vacancy, evidence-based CV improvement and career-related assistance. Responses must be grounded in the user's CV/profile and vacancy data. The system must distinguish observed user experience from suggested wording and must never fabricate qualifications, skills or employment history.

### Provider and model controls

- Keep hosted provider integrations behind one small application interface and keep provider-specific SDKs out of domain logic.
- Configure provider/model identifiers explicitly. Keep API keys server-side.
- Support Ollama as a development provider/runtime without making local model availability a production dependency.
- Select providers/models per task based on quality, structured-output reliability, latency, context size, privacy and cost.
- Cache deterministic enrichment using content hash plus prompt/schema version. Bound prompt size, output tokens, timeouts, concurrency and retries.
- Validate every structured response. Preserve original source content and evidence references; log provider/model and validation outcome, not secrets.
- Deterministic code owns identity, URLs, deduplication, timestamps, state transitions, hard quality gates, authorization, persistence and publishing.
- AI cannot override hard gates, infer removal from failed/partial extraction, or publish records directly.
- Keep a safe no-AI path: provider outage, malformed output, quota exhaustion or disabled configuration must not corrupt records or prevent deterministic workflows from operating.

### Implementation status and next work

The current Scout backend declares optional Gemini/Groq SDK dependencies and AI-related environment settings, but the example environment sets `AI_ENABLED=false`; these declarations are not evidence of a working feature. Audit the current code and tests before implementation. Deliver the provider foundation, local Ollama/Qwen validation, Scout enrichment use cases, Thungatha user-facing AI use cases and Camber feasibility as separate reviewable checkpoints. No paid plan or recurring cloud workload is authorized by this design.
\n\n## Company inclusion rule — 3 December 2026\n\nOnly companies deliberately added by the administrator are registered. Adding a company is the complete inclusion decision. All registered sources are automatically included in extraction batches. Remove employer approval, source verification, permission and activation states and checks from the application. The only company-management action is deletion. Source health and extraction outcomes are operational diagnostics only and never gate extraction inclusion.\n

## South African geographic reference and ingestion gate (decision: 5 December 2026)

### Reference-data strategy

Use the GeoNames country-specific South Africa extract (`ZA.zip`) as the initial source. Do not download the global GeoNames dataset. Process the extract offline and retain relevant populated-place records (feature class `P`) plus only the alternative names needed for reliable matching. Exclude unrelated feature classes. Before import, inspect the actual records, alternative-name coverage, duplicate/colliding names, source version and attribution requirements. Do not assume GeoNames provides complete South African suburb or municipality relationships; measure gaps before selecting supplementary data.

Import the compact processed records into the existing Scout PostgreSQL database. Keep the source ZIP and expanded dump outside the production database. Record dataset provenance/version and import timestamp. Measure row count and actual database storage usage; keep the footprint comfortably small relative to the 500 MB Supabase allowance. Refresh only through a deliberate dataset update/import, not during vacancy extraction. No live geocoding API or external per-vacancy lookup is required.

### Resolver contract and policy

All adapters map their source-specific location fields into a shared backend resolver input while preserving the raw employer-provided values. The resolver returns a structured outcome such as verified South African place, verified non-South-African place, remote, ambiguous or unknown, together with canonical place identity, aliases/match method and evidence. Do not allow each adapter to implement its own eligibility rules.

A unique recognised South African populated-place match is sufficient even when the employer supplies only a town/city name. Province and country are enrichment fields, not mandatory source fields. Country-only values (`South Africa`, `ZA`, `ZAF`) and province-only values never qualify. Explicit remote work designations are excluded even if the advertisement mentions South Africa. Verified international locations are rejected. Missing, unknown or ambiguous locations are not admitted and must remain observable as unresolved rather than guessed. Employer headquarters, employer address and unrelated job-description text are not vacancy-location evidence.

Exact normalized names and verified alternative names may auto-resolve. Fuzzy matching is candidate discovery only; it must not auto-approve a collision or ambiguous place. A multi-location vacancy must retain every supplied location and resolve each independently. A verified South African location can qualify the vacancy, without relabelling its other locations.

### Pipeline placement

Apply the shared geographic eligibility gate after source-specific extraction/normalization and before any vacancy persistence. Audit all active configured-ATS and career-page ingestion paths; do not assume the currently known `VacancyIngestionOperations.upsert_batch()` is the only persistence route. Keep company/source registration and discovery unchanged. Export filtering is a downstream presentation boundary and cannot replace ingestion eligibility.

Existing stored vacancies are not bulk-deleted or rewritten by this decision. Any backfill/removal requires a separate impact report, explicit approval and a separately controlled operation. Implementation and acceptance are tracked in REC-09 of `milestones/SPECIAL-RECURRING-EXTRACTION.md`.


## Location search proximity policy (decision: 8 December 2026)

- Vacancy eligibility and location search are separate concerns. The South African populated-place gate determines whether a vacancy may be ingested; proximity search only determines which already-eligible vacancies are returned for a location query.
- A location search uses the selected recognised place as its centre and a configurable proximity radius. The agreed default radius is **100 kilometres**.
- The 100 km radius is a search default, not a hardcoded eligibility rule. Keep it configurable so the product can change the default or allow a narrower/wider selection without changing ingestion rules.
- Include vacancies whose resolved place coordinates fall within the selected centre's radius. Do not include a separate place merely because it is commonly associated with the same metro or region.
- Preserve and display each vacancy's actual resolved place. A vacancy in Stellenbosch or Durbanville must not be relabelled as Cape Town; where included by distance, it remains identified by its own location.
- Use the locally stored geographic coordinates from the South African reference data. Do not add per-search or per-vacancy calls to the GeoNames service.
- This search policy does not relax the location eligibility rules, infer missing locations, or change the shared pre-persistence gate.
