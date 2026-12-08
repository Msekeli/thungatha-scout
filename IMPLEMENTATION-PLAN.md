# Thungatha Scout — Implementation Plan

**Status:** Active delivery roadmap  
**Updated:** 10 November 2026  
**Branch:** `dev`

## 1. Authority

- `THUNGATHA-SCOUT-SOURCE-OF-TRUTH.md` owns current product and architecture decisions.
- `TECHNICAL-APPROACH.md` describes the current implementation design.
- `CHATGPT-PROJECT-GUIDE.md` is the concise operating brief for ChatGPT Project work.
- `AGENTS.md` and `CODING-STANDARDS.md` govern all repository contributors and coding agents.
- Older milestone notes and research reports remain historical evidence. Where they conflict with the latest dated decision record, the latest decision record wins.

## 2. Product outcome

Scout is an unattended employer-sourced vacancy ingestion and publishing system for Thungatha. The administrator manually adds companies already chosen for inclusion and supplies their official careers/ATS URLs. Scout then retrieves, validates, normalises, deduplicates, tracks and publishes qualifying vacancies automatically.

Human review is exception-based, not a mandatory approval step for every vacancy. Only records that pass deterministic publication gates are published. Uncertain or incomplete records are held for review.

Greenhouse remains the proven reference adapter. South African employer careers-page coverage now determines the next platform investigation and adapter priorities. Initial geographic scope: South Africa for vacancy export, as recorded in the 9 November operating-model correction. No public job-search frontend or recruiter self-service.

## 3. Current architecture

| Responsibility                       | Technology / hosting                                                                                                                          |
| ------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------- |
| Admin frontend                       | React + TypeScript + Vite + Tailwind CSS v3; hosting pending                                                                                  |
| Backend API and scheduled processing | FastAPI (Python), separately executable workers; provider pending                                                                             |
| Scout operational database           | Dedicated Supabase PostgreSQL project                                                                                                         |
| Thungatha publication destination    | Existing Thungatha Supabase PostgreSQL project                                                                                                |
| ATS integrations                     | Greenhouse reference adapter; Lever integrated and accepted; Workable next, Workday second                                                    |
| Admin authentication                 | Supabase Auth; one configured administrator email only, public registration disabled; backend validates JWTs and enforces the email allowlist |

Azure Table Storage is not a v1 requirement. Keep the backend provider-portable and defer hosting selection until local implementation and workload verification are complete. Do not provision paid resources or upgrade the exhausted student subscription without explicit approval.

Scout and Thungatha databases are isolated. Scout retains raw operational, rejected, exception and history records. Only qualified published records cross to Thungatha.

## 4. Operating rules

- Company/source onboarding is direct; manually adding the company is the inclusion decision.
- Every registered source is immediately included in manual extraction batches. Automated scheduling remains deferred until separately implemented and approved.
- Auto-publication requires all configured hard quality gates to pass.
- Missing application URL, insufficient content, uncertain location, unresolved duplicate, malformed data, suspicious content or low-confidence classification creates an exception.
- Do not equate official ATS provenance with vacancy quality.
- AI can assist with extraction/classification but cannot bypass deterministic gates or fabricate evidence.
- Every automated decision is auditable.
- Failed/partial extraction cannot mark vacancies removed or expired.
- Publishing is idempotent and recoverable.
- No service-role credentials in the frontend.
- Repository-wide architecture limits: no handwritten source file may exceed 100 physical lines; descriptive naming conventions are strictly enforced across backend and frontend.

## 5. Delivery model

Build the product in **vertical slices**. A capability is not considered delivered merely because its adapter or API function works in isolation: expose it through the backend API, connect the relevant admin workflow, and verify the end-to-end path as soon as the underlying contract is stable.

Frontend and backend are therefore **cross-cutting implementation work**, not sequential silos. The admin foundation and shared UI patterns can be established early; each employer/source capability is then integrated progressively as its backend endpoint becomes available. Do not build a large disconnected frontend ahead of the API, and do not postpone all frontend work until both adapters are complete.

Employer discovery and adapter research continue in parallel with implementation. Research findings remain evidence until independently verified and recorded in the source registry; they do not block the first vertical slice.

## 6. Milestones

| Milestone | Name                                                 | Status                                                                                                                                       |
| --------- | ---------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| M0        | Repository Audit and Scope Lock                      | Accepted                                                                                                                                     |
| M1        | Employer Discovery and Source Registry               | In progress; runs in parallel with implementation                                                                                            |
| M2        | Backend Foundation and Scout Supabase Persistence    | In progress; checkpoint review/remaining contract work                                                                                       |
| M3        | Greenhouse Vertical Slice                            | In progress — user confirms extraction-to-Thungatha flow has been exercised; remaining Greenhouse/admin acceptance evidence must be recorded |
| M4        | South African Careers Crawling and Platform Coverage | Reprioritised — preserve Greenhouse/Lever/Teamtailor work; investigate South African enterprise and local platforms before more adapters     |
| M5        | Cross-cutting Admin UI and API Integration           | In progress alongside M3 and M4 when its checkpoints begin                                                                                   |
| M6        | Fourth-Employer Compatibility Test                   | Not started                                                                                                                                  |
| M7        | Vacancy Quality, Lifecycle and Exception Review      | Not started                                                                                                                                  |
| M8        | Scheduling and Thungatha Publishing                  | Not started                                                                                                                                  |
| M9        | Security, Hosting, Recovery and Release Acceptance   | Not started                                                                                                                                  |
| M10       | Docker Containerisation and Packaging                | Not started                                                                                                                                  |

### M2 — Backend foundation and Scout Supabase persistence

Deliver a runnable Python backend, configuration/secrets boundary, Scout Supabase schema/migrations, health endpoint, API error contract, test setup and initial repositories.

Acceptance: local startup; reproducible schema; connectivity test; employer/source persistence through backend services; documented API error behaviour; no secrets committed.

Close the persistence checkpoint using actual local/cloud test evidence. Define the Thungatha publishing boundary separately; do not mix destination credentials or tables into Scout persistence. Do not mark any checkpoint Accepted without explicit user approval.

### M3 — Greenhouse vertical slice

Deliver the reusable Greenhouse adapter and first complete employer/source workflow.

Checkpoints:

- Registry schemas, loading and validation.
- Common ATS adapter contract.
- Greenhouse URL inspection and board configuration extraction from careers-page links, embeds, inline API configuration and generic employer/domain candidates. Validate candidate tokens against public Greenhouse board metadata and the supplied employer identity; a `gh_jid` value is a job ID, not a board token. Do not require an individual job URL or employer-specific code. Persist the pasted careers page as source evidence, separately from the employer homepage URL.
- Greenhouse vacancy retrieval, complete-board validation, full `content=true` description handling, and normalisation. The public Job Board list endpoint returns all published jobs; validate `meta.total` rather than inventing page-based pagination.
- Backend API endpoints for source inspection, preview, connection test and retrieval.
- Admin URL-entry uses one Add Company action: detect/validate the ATS board as part of submission, register the employer/source, then start vacancy extraction. Detection must not retrieve vacancies. Show progress during remote discovery, register company/source immediately, and run vacancy extraction in the background with a later imported-count or failure notification in Companies. Keep registration copy neutral; do not present named employers as supported examples.
- Jobs workspace supports selecting a vacancy to inspect its full description and a clearly labelled draft Thungatha payload preview; inspection does not publish.
- Vacancy management includes a dedicated detail endpoint, separate original-job and apply links, review states (pending, needs verification, verified, rejected), review notes, and soft archive/restore. Lifecycle status remains separate from operator review status.
- Employer branding persistence includes optional logo URL and source URL fields; the company profile can maintain those URLs and the admin displays a logo when supplied. Logo discovery remains a separate follow-up.
- Validate the three selected Greenhouse employers using live evidence. The current candidate cohort is Takealot Group, Impact.com and Ozow; each employer's live retrieval capability must be tested independently.

Acceptance: adding another Greenhouse employer requires registry configuration, not employer-specific adapter code; supported URL forms, complete-board counts, full descriptions, meaningful vacancy data and failure outcomes are tested; the admin can complete source onboarding, extraction and vacancy inspection end to end.

### M4 — South African careers crawling and platform coverage

M4 is reprioritised around verified South African employer coverage. The previous Personio/Recruitee-first sequence is superseded. Existing Greenhouse, Lever and Teamtailor work is retained; do not delete accepted code, registry entries or historical evidence.

Read `docs/CAREER-PAGE-CRAWLER-IMPLEMENTATION.md` for the detailed crawler architecture, platform candidates, evidence scorecard and acceptance criteria.

M4 checkpoints:

- **M4-SA-A — Crawler foundation and source fingerprinting.** Use Crawlee for bounded public careers-page discovery, redirects, link extraction, platform fingerprints and source observations. Start with HTTP crawling; use Crawlee's Playwright integration only when evidence requires a browser. Route known ATS sources to existing adapters. Use generic HTML/JSON extraction only where no suitable adapter exists.
- **M4-SA-B — Workable adapter implementation and live validation.** Implement the documented public careers endpoint retrieval path using the existing adapter contract. Test LekkeSlaap, Electrum and GoTyme Bank; verify board identity, list completeness, descriptions, locations, stable IDs, application URLs, response limits and failure semantics. Do not confuse the public widget with Workable's authenticated customer API.
- **M4-SA-C — Workday adapter implementation and live validation.** Reactivate the observed public CXS JSON strategy after Workable. Start with the Old Mutual source mapping; validate host, tenant and site parsing, paginated listing, detail retrieval, result caps and exact application destinations. Pick n Pay remains an unverified mapping until its official career URL and site identifier are confirmed.
- **M4-SA-D — SAP SuccessFactors employer-specific investigation.** Investigate Sanlam and Capitec Bank after Workable and Workday. Use Crawlee HTTP-first to inspect each official careers site, redirects, sitemaps, structured data, embedded JSON and public network requests; use bounded Playwright only when evidence requires it. Keep employer-specific retrieval profiles in source configuration. Generalise a reusable SuccessFactors adapter only if a stable permitted pattern is shared; otherwise use the generic crawler with explicit per-employer configuration. Do not build on the retiring legacy RSS/XML response.
- **M4-SA-G — Additional platform investigation and evidence-ranked integration.** Continue with SmartRecruiters, BambooHR, Breezy HR, Simplify.hr, eRecruit and other candidates according to verified South African employer coverage. Implement only where a reliable, permitted retrieval path is demonstrated. Do not conflate eRecruit with Graylink Neptune.

Greenhouse remains the architectural reference. Existing Lever and Teamtailor work is retained. Workable is implementation priority 1, Workday priority 2, and SuccessFactors is the next employer-specific investigation. Other candidates remain in the registry without being represented as implemented.

Crawlee is a local framework dependency, not a commitment to Apify hosting. Keep the worker portable and locally runnable. Do not enable hosted/recurring workloads or paid usage without explicit approval and cost review.

Acceptance: the crawler demonstrates bounded careers-page discovery and platform fingerprinting; known ATS sources route to existing adapters; generic pages use the shared extraction contract; source evidence and crawl completeness are persisted; representative South African employers establish useful unique-employer coverage; no second database or direct Thungatha writes are introduced. All adapter implementation requires evidence and tests, not platform-name popularity claims.

### M5 — Cross-cutting admin UI and API integration

This milestone runs alongside M3 and M4. It is not a gate that begins only after both adapters are complete.

Deliver the private React admin incrementally:

- Admin app foundation, Supabase Auth sign-in and protected routes.
- Companies and sources list/detail workflows.
- URL-first Add Company flow: paste URL, detect supported ATS, preview metadata/configuration, allow manual fallback, inspect employer/source details.
- Source connection test, operational status and useful error feedback.
- Progressive Greenhouse integration and adapter workflows as each API contract stabilises. Workable is first, followed by Workday.
- Dashboard, vacancies and exception/review views when their backend capabilities are ready.
- Vacancy detail, review, and archive/restore controls integrated against the management API.

Acceptance: the admin uses authenticated backend APIs; backend independently enforces the administrator allowlist; source add/edit/test works; no service-role key or privileged credential reaches the browser. Each delivered vertical slice has an end-to-end test.

### M6 — Fourth-employer compatibility test

Select a held-out employer not used to implement the adapters. Paste its official careers/ATS URL through the admin workflow.

Acceptance: Scout detects and configures the supported ATS, previews the source, retrieves meaningful vacancies and registers the source without employer-specific code changes. Record any unsupported URL patterns or manual fallback required. This is the generalisation test, not another implementation cohort.

### M7 — Vacancy quality, lifecycle and exception review

Implement normalisation, source-scoped identity, content hashing, vacancy version history, deterministic freshness/completeness/location/application URL/duplicate checks, exception queue and auditable decisions. The dedicated `milestones/SPECIAL-POST-EXTRACTION-CLEANING.md` defines the separate post-extraction cleanup and AI-cleaning workflow.

Recurring extraction is insert-only for new source/job identities and does not clean or update existing vacancies. The shared geographic rule requires a recognised South African populated place before new vacancy persistence. Post-extraction backfills deterministic classifications over the stored Scout population, then processes incrementally. It sends every eligible vacancy requiring cleaning through AI, reusing a successful result only for the same relevant content fingerprint and prompt/schema version. Extraction frequency or observation timestamps alone must not trigger another AI call. The 35-day recurring-extraction admission check applies to incoming records; post-extraction's 35-day **Expired** category applies to stored records and is not proof of lifecycle closure or an automatic lifecycle transition. Extraction and cleaning outcomes remain independent. Publication remains governed by deterministic gates; whether successful AI cleaning is a hard publication prerequisite is unresolved and must be decided before implementation.

Acceptance: qualifying records become auto-publish eligible; hard failures are suppressed; uncertain cases are held; unchanged records do not create versions or repeat AI work; failed/partial runs do not expire vacancies; lifecycle reconciliation requires a sufficiently complete successful inventory.

### M8 — Scheduling and Thungatha publishing (deferred until after first hosting)

The first production deployment uses the existing administrator-triggered manual retrieval workflow. Automated scheduling is not a release prerequisite. Preserve the target cadence of two starts per day, 12 hours apart, at 06:00 and 18:00 Africa/Johannesburg, with a maximum one-hour execution duration per run.

Before first hosting, verify the manual recurring-extraction path end to end: authenticated admin trigger, run creation/status, source-level progress/outcomes, persistence, partial/failure visibility and idempotent downstream behavior. Do not imply that the scheduler is connected.

After hosting, implement and explicitly accept the scheduler/worker with overlap protection, per-source progress, bounded retries/backoff and run metrics. The scheduler must call the same recurring-extraction workflow as the manual button. It does not automatically schedule post-extraction cleaning; that trigger is a separate decision. Publishing remains a separate deterministic downstream responsibility.

Acceptance for the deferred scheduler checkpoint: unattended recurring-extraction runs work at the configured local times; overlap is prevented; only records passing deterministic publication gates publish; duplicate publishing is prevented; failed publication recovers; destination receives only the required public-facing fields. The unresolved dependency between successful AI cleaning and publication must be decided before implementing that handoff. Keep Scout and Thungatha persistence isolated.

### M10 — Docker containerisation and packaging

This is a final packaging checkpoint, not an early development dependency. Start only after the full application, API, scheduled worker and critical workflows pass local verification without Docker.

- Add a backend Dockerfile and `.dockerignore` using the existing Python dependency/configuration setup.
- Build one reusable backend image; support separate API and scheduled-worker commands without duplicating application code.
- Keep Scout Supabase and Thungatha Supabase external; do not add a database container.
- Pass secrets and environment-specific settings at runtime; never bake credentials into the image.
- Verify image build, API startup/health, worker execution, graceful shutdown, timeout handling and database connectivity locally.
- Document local build/run commands and the eventual host's runtime requirements.

Acceptance: both API and worker run successfully from the same versioned image in local container tests; no credentials are embedded; application behavior matches the already accepted non-container local run. Docker packaging does not itself authorize cloud deployment or paid resources.

### M9 — Security, authentication, initial hosting and release

This is the first-deployment gate. The order is manual retrieval verification, security hardening, single-admin authentication, then hosting.

1. Verify the existing manual extraction workflow end to end. Do not block first hosting on automated scheduling.
2. Audit every API route and enforce backend administrator authorization on every admin operation. Keep machine-to-machine vacancy export authentication separate.
3. Review production CORS, environment configuration, secret handling, input validation, error handling, logging and database permissions. Resolve redirect-hop/SSRF protections before enabling unrestricted user-supplied career-page crawling.
4. Complete Supabase Auth for the one configured administrator email. Disable public registration. Verify token validation and the backend email allowlist; frontend route guards alone are insufficient.
5. Deploy the frontend to Vercel and the FastAPI backend to Heroku using the Python deployment path. Keep the core backend provider-neutral and both Supabase projects separate.
6. Verify production configuration, health checks, login, manual retrieval, persistence, admin views, protected export, failure behavior, cost and recovery basics. Obtain explicit user acceptance.

Automated scheduling, broader ATS/crawler expansion and other unfinished product capabilities continue after hosting. Heroku is the initial backend host, not a permanent provider lock-in. Docker is not required for this deployment; retain it as a later packaging milestone.

Acceptance: manual retrieval works in production; all admin routes are server-protected; the single-email Supabase Auth restriction is verified; public sign-up is disabled; production CORS/secrets/database settings are correct; critical flows pass; cost and recovery considerations are reviewed; user accepts release. Scheduler acceptance is not part of this gate.

## 7. Immediate execution sequence

**Special priority override — 2 December 2026:** The next implementation work on `dev` is `SPECIAL-AI-RUN-OPERATIONS`, documented in `milestones/SPECIAL-AI-RUN-OPERATIONS.md`. It is an immediate special milestone, not a late numbered milestone and not deferred behind the existing adapter sequence. Pause unrelated roadmap work until this special milestone is reviewed and accepted. It does not activate automated scheduling. Existing milestone records and completed work remain intact.

1. Finish the outstanding M2 review items using the current repository and test evidence. Do not redo completed persistence work.
2. Close any remaining M2 API/error and publishing-contract decisions as separate, bounded checkpoints; keep Scout operational persistence separate from Thungatha's destination.
3. Continue M3: complete registry schema/loading/validation and the common adapter contract; extend Greenhouse inspection into persisted extraction and vacancy listing.
4. Complete the Greenhouse backend slice and connect the admin workflow: retrieve and persist full descriptions, inspect a selected vacancy in the Jobs workspace, and verify the draft Thungatha payload without publishing.
5. Implement M4 in the ranked waves recorded in `docs/ATS-PLATFORM-RESEARCH.md`; start with the easy public feeds/endpoints, retain hard platforms and Placement Partner in the documented backlog, and use the shared adapter contract.
6. Run the six-employer validation cohort, recording technical retrieval outcomes and limitations.
7. Run the held-out fourth-employer compatibility test through the admin UI.
8. Complete the quality/lifecycle/exception work required for a safe manual extraction workflow. Verify manual retrieval end to end; do not wait for automated scheduling.
9. Complete the production security review and verify backend authorization on every admin route, export-key separation, CORS, secrets, input boundaries and crawler SSRF protections.
10. Complete and verify single-admin Supabase authentication. Disable public registration and enforce the configured email allowlist in the backend.
11. Deploy the frontend to Vercel and the FastAPI backend to Heroku using the Python deployment path. Verify the production manual workflow, login and critical data boundaries before release acceptance.
12. After hosting, continue the remaining ATS/crawler, AI, lifecycle and quality work. Implement automated scheduling when ready and explicitly accepted.
13. Keep Docker as a later packaging/portability checkpoint, not a first-deployment dependency.

## 8. Acceptance and evidence

Use statuses: Not started, In progress, Blocked, In review, Accepted. Never mark work accepted without recorded checks/evidence and explicit user acceptance. Record exactly which commands were run; do not claim tests or deployments that were not performed. Keep each checkpoint bounded, reviewable and reversible.

## Operating-model correction — 9 November 2026

The older implementation steps requiring employer/source verification, source permission decisions, company approval, Cape Town presence checks, or vacancy-by-vacancy approval are superseded.

Current acceptance requirements:

- Company and source registration is direct, without approval/verification states.
- Greenhouse and Lever URLs are detected from pasted careers/board URLs and register employers outside the static registry.
- South African relevance is evaluated per vacancy location, never from employer country or headquarters.
- Only South African vacancies are exported to Thungatha; all is an internal unfiltered view and must not be the publication default.
- Admin can permanently delete a company and archive a vacancy. No other approval workflow is required.
- Preserve source previews and extraction-run history as operational diagnostics.
- Keep provider adapters isolated and the shared ingestion/export pipeline maintainable.

## M4 status update — 10 November 2026

Lever's M4-LEVER-A and M4-LEVER-B checkpoints are accepted. The user verified the live admin workflow: Lever employers registered through both the frontend and backend configuration paths have extracted vacancies persisted and visible in the Companies and Jobs views.

Regression evidence supplied by the user: backend unit suite **160 passed**; frontend typecheck and production build passed; frontend source line-limit and naming checks passed. See `milestones/M4-ATS-ADAPTER-EXPANSION.md` for the checkpoint evidence.

Continue M4 with **M4-TEAMTAILOR-A**. Ashby remains deferred pending its partner response. M4 as a whole remains in progress until the remaining first-wave adapters reach accepted or evidence-backed deferred outcomes.

## South African coverage reprioritisation — 11 November 2026

The former international-first M4 adapter sequence is superseded by M4-SA. The objective is to maximise verified unique South African direct-employer coverage, not the number of ATS integrations. See `docs/CAREER-PAGE-CRAWLER-IMPLEMENTATION.md` for crawler responsibilities, platform candidates, employer leads, evidence scorecard and acceptance criteria. Existing Greenhouse, Lever and Teamtailor work is preserved. No adapter is removed by this decision.

## Crawlee and AI architecture update — 12 November 2026

The user approved replacing the 11 November Scrapy proposal with Crawlee for Python. See `docs/CAREER-PAGE-CRAWLER-IMPLEMENTATION.md` and the 12 November decision record in the source of truth.

M4-SA-A now uses Crawlee for bounded HTTP-first careers discovery, link/redirect inspection and source fingerprinting. Playwright is an evidence-driven fallback. Known ATS platforms route to existing adapters; generic extraction is used only for non-standard public pages. The crawler hands results to existing Scout services and persistence; it does not create another pipeline or write directly to Thungatha.

Add a parallel **AI provider foundation** task: Gemini and Groq behind one replaceable interface, deterministic-first extraction, primary/fallback provider selection, content-hash and prompt/schema-version caching, strict structured-output validation, bounded tokens/timeouts/retries and mocked tests. AI is opt-in; it cannot approve sources, invent facts, override gates or publish.

Backend dependency groups are `crawler` (Crawlee with Playwright integration) and `ai` (Google GenAI and Groq SDKs), alongside `dev`. Local setup installs `.[dev,crawler,ai]`. Environment settings are documented in `backend/.env.example`; credentials are never committed. Crawling and AI remain disabled until the user configures local settings and verifies them. No Apify hosting, paid services or recurring hosted workload is approved.

## Zyte crawler hosting approval — 12 November 2026

The user approved use of the one-free-unit Zyte Scrapy Cloud benefit included in the GitHub Student Developer Pack. Zyte Scrapy Cloud is the selected hosting target for the crawler worker only; FastAPI and frontend hosting remain undecided. Keep Crawlee as the worker framework. The cloud package will be a minimal Scrapy-compatible project that declares a standalone Python entry script, as supported by Zyte documentation. Scrapy is a packaging/runtime compatibility layer only; do not port crawler logic or create a parallel pipeline.

Add a deployment checkpoint after M4-SA-A has produced a working local worker: package and deploy the worker; verify dependencies and Python compatibility on Zyte's supported stack; pass credentials through project/job environment settings without committing secrets; verify Scout database connectivity, bounded one-hour execution, single-unit memory limits, graceful shutdown, logs and job outcomes; then manually run one controlled job before configuring the 06:00/18:00 Africa/Johannesburg schedule. Do not enable recurring jobs until the manual run is accepted. The student entitlement authorizes use of its included unit only; no paid upgrade, extra unit or Zyte API spend is approved.

Official deployment constraints and the implementation checkpoint are recorded in `milestones/M4-SA-CAREERS-CRAWLER.md`. This is hosting approval, not evidence of a successful deployment.

## ATS implementation order update — 12 November 2026

The user selected this sequence: **Workable → Workday → SAP SuccessFactors investigation**. This supersedes the earlier M4 ranking for the next implementation work without deleting historical research or existing adapters.

- Workable is the immediate adapter target. Its public careers endpoint is documented; validate its live behavior and redirects; validate representative South African employer boards and exact application destinations before production claims.
- Workday is reactivated as the second adapter target. Its public CXS endpoint is also observed/undocumented; prove configuration-driven reuse across employers and understand pagination/result caps.
- SuccessFactors follows as an employer-specific Crawlee investigation, starting with Sanlam and Capitec Bank. Do not assume one universal tenant endpoint. HTTP-first inspection and bounded browser fallback are discovery methods, not permission to bypass access restrictions. Only create a reusable adapter if the evidence demonstrates a stable common pattern; otherwise use generic crawler retrieval with explicit per-employer profiles.
- Existing Greenhouse, Lever and Teamtailor work is preserved. All new retrieval continues through the common adapter contract and shared Scout persistence, quality, lifecycle and publishing pipeline.
  \n\n## M4-SA-C progress — 12 November 2026\n\nThe Workday adapter implementation and mocked tests are committed to `dev`. It uses the common `ATSAdapter` contract and is registered in shared extraction and preview. URL parsing derives host cluster, tenant and site from the supplied Workday board URL. Listing retrieval uses bounded 20-item CXS pages and marks inventories partial at the 2,000-result ceiling; detail requests provide descriptions and application destinations. DigiOutsource is recorded from its official Super Group careers link. Opt-in live smoke tests cover DigiOutsource and Old Mutual, but have not yet been run. On the latest recorded CI run, 253 tests passed and 3 were skipped; 2 unrelated repository failures remain (the Workable logo-host assertion and five pre-existing line-limit violations outside Workday). The failed test job prevented naming and frontend typecheck/build steps from running. Repository formatting succeeded. Do not claim live Workday support until both tenant tests pass and the results are reviewed.\n

## Immediate priority scope expansion — 2 December 2026

The immediate `SPECIAL-AI-RUN-OPERATIONS` milestone also owns a complete inventory of current and planned AI usage (including local employer discovery, careers/ATS discovery, employer/source assistance, vacancy enrichment/classification and logo assessment) and a reviewed target repository structure with a staged file-move plan. This is not a licence to add AI indiscriminately or perform a cosmetic mass rename. Evidence, deterministic authority, compatibility and regression checks are required. See the milestone for details.
\n\n## Company inclusion decision — 3 December 2026\n\nOnly companies deliberately added by the administrator are registered. Adding a company is the sole inclusion decision. Every registered source is included in extraction batches automatically. Employer approval, source verification, permission and activation states, endpoints, UI controls and batch eligibility checks are removed. The only company-management action is deletion. Operational source health and extraction outcomes remain diagnostics only.\n

## Special checkpoint addition — REC-09 South African geographic verification (5 December 2026)

REC-09 is added to `milestones/SPECIAL-RECURRING-EXTRACTION.md` as a planned checkpoint. It does not replace or rewrite REC-01 through REC-08 evidence and does not change company/source registration or discovery.

**Goal:** enforce one shared, deterministic South African vacancy-location eligibility gate before persistence. A recognised South African populated place is sufficient even when the employer omits province and country. Country-only (`South Africa`, `ZA`, `ZAF`) and province-only values do not qualify. Explicit remote vacancies and verified international locations are rejected. Missing, unknown and ambiguous locations are not admitted and remain observable as unresolved. Employer headquarters and unrelated description text are not evidence.

**Reference data:** begin with GeoNames `ZA.zip` only. Offline-filter relevant populated-place records (feature class `P`) and required alternative names; inspect coverage, collisions and attribution; import a compact versioned dataset into existing Scout PostgreSQL; measure its actual footprint against the 500 MB Supabase allowance. Do not use the worldwide dump or add live geocoding calls. Supplement gaps only after inspecting actual extraction evidence.

**Sequence:** inspect dataset → filter/import and measure → define resolver contract → audit all ATS and career-page persistence paths → integrate shared pre-persistence gate → add deterministic tests → report existing-record impact separately. No existing vacancy bulk deletion or mutation is authorized by REC-09.

**Status:** In progress on `dev`. The deterministic resolver, shared persistence gate, exclusion evidence, reference schema/importer and regression tests are implemented. All 33 migrations have been applied successfully to a disposable PostgreSQL 16 database; the `excluded_location` status constraint and idempotent alias upsert were verified. The focused geography/persistence suite passed 44 tests, and repository formatting passed. The focused REC-09 suite passed 45 tests and all 33 migrations passed on disposable PostgreSQL 16. The full backend suite reported 507 passed, 3 skipped and 2 failures: one existing extraction-batch read assertion and the repository line-limit guard for five protected, pre-existing files. Repository formatting passed. GeoNames CC BY 4.0 attribution is documented; the offline ISO country reference adds no runtime dependency. A read-only existing-vacancy impact report script is available at `backend/scripts/report-geographic-vacancy-impact.py`, but has not been run without production read-only access and imported reference data. Production reference-data import and actual storage-footprint measurement remain outstanding. No existing vacancy rows have been bulk-mutated or deleted. REC-09 remains unaccepted until the remaining evidence is complete and the user reviews it.

## Location search proximity policy (decision: 8 December 2026)

- Vacancy eligibility and location search are separate concerns. The South African populated-place gate determines whether a vacancy may be ingested; proximity search only determines which already-eligible vacancies are returned for a location query.
- A location search uses the selected recognised place as its centre and a configurable proximity radius. The agreed default radius is **100 kilometres**.
- The 100 km radius is a search default, not a hardcoded eligibility rule. Keep it configurable so the product can change the default or allow a narrower/wider selection without changing ingestion rules.
- Include vacancies whose resolved place coordinates fall within the selected centre's radius. Do not include a separate place merely because it is commonly associated with the same metro or region.
- Preserve and display each vacancy's actual resolved place. A vacancy in Stellenbosch or Durbanville must not be relabelled as Cape Town; where included by distance, it remains identified by its own location.
- Use the locally stored geographic coordinates from the South African reference data. Do not add per-search or per-vacancy calls to the GeoNames service.
- This search policy does not relax the location eligibility rules, infer missing locations, or change the shared pre-persistence gate.
