# Thungatha Scout — Source of Truth

**Status:** Proposed baseline for review  
**Updated:** 8 December 2026

## Purpose

Thungatha Scout manages companies deliberately added by the administrator, retrieves and tracks vacancies from their registered recruitment sources, and publishes qualifying vacancy data to Thungatha. A minimal private admin UI supports company and source management and operational exception handling.

## Scope

In scope: manual company registration; official careers-page/ATS URL inspection and configuration; classification; multiple sources per company; vacancy extraction, normalization, deduplication and lifecycle tracking; exception handling; quality-gated publication; operational monitoring.

Out of scope for the initial release: a public job-search frontend duplicating Thungatha, recruiter self-service, complex multi-user administration, and autonomous AI agents.

## Geography and discovery rules

- The supported vacancy catalogue is South Africa-wide. Vacancy eligibility is based on the vacancy's own verifiable work-location evidence, not the employer's headquarters, registered address or general company location.
- A recognised South African populated place is sufficient; the source does not need to provide a province or country. Country-only and province-only values are insufficient.
- All vacancies explicitly described as remote are excluded, including `Remote - Cape Town`, `Remote - South Africa`, remote/hybrid combinations, and listings that include both a South African office and a remote option. A recognised South African populated place does not override an explicit remote designation. Verified international locations are also rejected.
- Country-only values (including `South Africa`, `ZA` and `ZAF`) and province-only values are rejected because they do not identify a populated place.
- Missing, unknown or ambiguous locations are not accepted as eligible vacancies. Preserve the raw location evidence and mark the outcome unresolved/reviewable; never guess or auto-approve using fuzzy similarity alone.
- Do not infer a vacancy's location from the employer's headquarters, registered address, company country or unrelated job-description text.
- Apply the shared deterministic geographic gate after source-specific extraction/normalisation and before vacancy persistence across all ingestion paths. Admin filters and publication filters do not replace this gate.
- Employer discovery and company registration remain broad across industries and sizes. Do not filter employer discovery by job title, industry or company size.
- Only companies deliberately added by the administrator are registered. Adding a company is the complete inclusion decision; every registered source is included in extraction automatically. No employer/source approval, verification, permission or activation gate exists.
- A careers page may redirect to an ATS when the relationship to the company is evidenced.
- Employer discovery uses broad careers-page discovery and a separately measured ATS-footprint discovery process. ATS identifiers and third-party directories are leads; the official employer website must support the claimed relationship.
- Measure unique employer candidates and registered employers separately from ATS board counts and vacancy counts. Report search failure separately from a successful search returning no results.

## Organization classification

Use `direct_employer`, `recruitment_agency`, `staffing_company`, `hybrid`, `other`, or `unresolved`. Keep agencies/staffing firms separate from the direct-employer dataset. Do not automatically reject hybrid organizations; record evidence and review ambiguous cases.

## Company and source management

A company is registered only when the administrator deliberately adds it. Adding a company is the complete inclusion decision, and all registered sources are included in extraction batches automatically. Companies have no approval, review, verification, permission or activation states. The only company-management action is deletion. Sources may be added or edited as configuration; operational extraction outcomes and computed source health are diagnostics only and never gate extraction inclusion.

## Vacancy rules

Retain, where available: stable ID, company/source IDs, source job ID, title, description, location, employment type, source and application URLs, first/last seen, last checked, content fingerprint, status and publication state.

Statuses: `active`, `possibly_expired`, `expired`, `removed`, `unavailable`, `needs_review`. A timeout, rate limit, or source outage must not immediately expire vacancies. Do not deduplicate on title alone. Preserve source evidence.

## Quality and publishing

Company registration does not require a review state. Vacancy publication is governed by deterministic vacancy-quality and geographic rules, not employer/source approval. Publish qualifying records to Thungatha’s Supabase project. Scout’s internal state stays separate. Publishing must be idempotent and send only new/changed records where possible.

## Scheduling

- Vacancy extraction target: two scheduled starts per day, 12 hours apart, at 06:00 and 18:00 in the `Africa/Johannesburg` timezone.
- The schedule is not active in the current manual-first workflow. Activate it only after the application is hosted and the scheduler/worker has been implemented, tested and explicitly accepted.
- The future scheduler must invoke the same recurring-extraction workflow used by the existing manual trigger; it must not introduce a second extraction implementation.
- Each run has a maximum execution duration of one hour, not a target runtime. Exit when assigned work is complete, prevent overlapping runs, use bounded retries and keep the schedule/limits configurable.
- Recurring extraction and post-extraction cleaning are separate workflows. Extraction persists eligible new vacancies; post-extraction consumes safely persisted records. Cleaning failure must not change or roll back the extraction outcome.
- Post-extraction may be run independently for backfill and incremental processing. Its automatic trigger/orchestration is not implied by the recurring-extraction schedule and must be specified separately before implementation.
- Publishing and lifecycle reconciliation remain separate downstream responsibilities. Failed or partial extraction must not expire vacancies; lifecycle reconciliation requires sufficiently complete successful inventory evidence.

## AI principles

- Ollama is the default local inference runtime during development and testing. Qwen 3.5 4B is the initial local model candidate. Gemini and Groq are hosted providers behind a replaceable interface; configure a primary and optional fallback rather than calling both for every record.
- General AI-assisted extraction, classification and ambiguous-data resolution remain selective: use AI where deterministic extraction is insufficient or the source is genuinely difficult to interpret.
- The dedicated post-extraction cleaning workflow has a separate mandatory rule: every geographically and date-eligible vacancy that requires cleaning must receive AI cleaning unless a successful result already exists for the same relevant normalized-content fingerprint and cleaning prompt/schema version.
- A changed fingerprint, prompt/schema version change or explicit retry/reprocess can require another cleaning call. Extraction frequency, batch IDs and observation timestamps alone must not invalidate a successful cleaning result.
- Post-extraction AI cleaning produces only a short role description, essential **Requirements**, and desirable **Nice-to-have requirements**. Benefits are excluded. Preserve source meaning and facts; do not invent vacancy details.
- Deterministic code remains authoritative for source/job identity, geographic eligibility, freshness, deduplication, lifecycle/status, scheduling, hard quality gates, authorization, database writes and publishing. AI cannot approve sources, bypass hard gates or publish.
- Preserve the original normalized source description separately from AI-cleaned output. Do not retain full HTML/page snapshots by default. Send only relevant vacancy fields and normalized source text to AI.
- Validate structured AI output against its schema and source evidence. Bound input, output tokens, latency, concurrency and retries. Record model/provider and validation outcomes without logging secrets or unnecessary personal information.
- AI unavailability or invalid output is a visible cleaning failure for an eligible vacancy; it must not be silently treated as successful cleaning or cause deletion.
- Verify current models, API quotas, student/free-tier eligibility, data-use terms and costs before enabling hosted usage.

## Cost and security

The project is being built with limited Azure student credits (approximately USD $68 at document creation). Prefer consumption-based execution where suitable, avoid unjustified always-on resources, limit browser automation and AI calls, and monitor usage. The admin UI must authenticate and the backend must authorize every privileged action. Never hardcode credentials or expose service-role/API keys in frontend code.

## Future scope

A recruiter portal may be considered later. Recruiter-submitted jobs require separate ownership, provenance, verification, and moderation rules; they are not in the initial release.

## Decision governance

When decisions change, record date, reason, and impact; update affected documents. Inspect the live repository/tests before implementation. Historical Greenhouse-only notes and reports are evidence of prior experiments, not proof of current behavior.

## Decision record — South African vacancy geography (8 December 2026)

The user confirmed that Scout's vacancy catalogue is South Africa-wide, not Cape Town-only. This decision supersedes earlier Cape Town-only vacancy-geography statements.

- A vacancy may qualify when its own work-location evidence resolves to a recognised South African populated place (town/city/locality). The employer does not need to provide the province or country.
- Country-only values (`South Africa`, `ZA`, `ZAF`) and province-only values do not qualify.
- All explicitly remote roles are excluded, regardless of whether a city, province or South African country is also mentioned.
- Missing, unknown or ambiguous locations are not accepted as eligible vacancies; they are automatically persisted as `excluded_location` with structured evidence. There is no human approval, pending state or manual review queue.
- Do not infer vacancy location from employer headquarters, employer address, company country or incidental job-description text.
- Use the GeoNames South Africa country extract (`ZA.zip`) as the initial local reference dataset. Include relevant populated-place feature-class-P records without population thresholds and eligible English/language-neutral aliases. Resolve locations locally; do not call GeoNames or another external geocoder during extraction.
- Preserve the employer-provided location and the overall and per-component resolution evidence. For multiple locations, resolve each independently; a verified South African place qualifies the vacancy while other components retain their own outcomes.
- Apply one shared deterministic geographic eligibility gate to all vacancy-ingestion paths before persistence. Only verified South African populated places are active; other fresh incoming vacancies are persisted as excluded. Fuzzy matching never auto-resolves.
- Incoming freshness is a separate admission check: a valid `published_at` date takes precedence; `source_updated_at` is fallback only when publication date is missing or invalid. The 35-day boundary is inclusive. Vacancies with neither usable date remain admitted but are diagnosed as undated.
- REC-09 implementation is in progress on `dev`. The complete migration sequence and neutral-language alias upsert passed against a disposable PostgreSQL 16 database; the latest focused REC-09 suite passed 45 tests. Repository formatting passed. The full backend suite reported 507 passed, 3 skipped and 2 failures: an existing extraction-batch read assertion and the line-limit guard for five protected, pre-existing files. Those files remain untouched.
- GeoNames data is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) and requires attribution to [GeoNames](https://www.geonames.org/); its terms describe the data as provided without warranty. The offline ISO country reference is bundled, generated from pycountry 24.6.1, and introduces no runtime dependency. The actual GeoNames reference files are not present in the execution environment, so reference import, source checksums, coverage/collision analysis and storage-footprint measurement remain outstanding. A read-only report script is available at `backend/scripts/report-geographic-vacancy-impact.py`, but it has not been run because production read-only access and the imported reference dataset are not available here. The full backend suite reported 507 passed, 3 skipped and 2 failures: one existing extraction-batch read assertion and the repository line-limit guard for five protected, pre-existing files. The focused REC-09 suite passed 45 tests; all 33 migrations passed on disposable PostgreSQL 16. Do not mutate or delete existing vacancy rows under this checkpoint.
- This decision changes vacancy geography only. It does not independently expand or alter employer discovery, company registration or source onboarding rules.

The earlier Cape Town-specific discovery decision remains historical employer-discovery context only; it must not be interpreted as a Cape Town restriction on vacancy eligibility.

## Location search proximity policy (decision: 8 December 2026)

- Vacancy eligibility and location search are separate concerns. The South African populated-place gate determines whether a vacancy may be ingested; proximity search only determines which already-eligible vacancies are returned for a location query.
- A location search uses the selected recognised place as its centre and a configurable proximity radius. The agreed default radius is **100 kilometres**.
- The 100 km radius is a search default, not a hardcoded eligibility rule. Keep it configurable so the product can change the default or allow a narrower/wider selection without changing ingestion rules.
- Include vacancies whose resolved place coordinates fall within the selected centre's radius. Do not include a separate place merely because it is commonly associated with the same metro or region.
- Preserve and display each vacancy's actual resolved place. A vacancy in Stellenbosch or Durbanville must not be relabelled as Cape Town; where included by distance, it remains identified by its own location.
- Use the locally stored geographic coordinates from the South African reference data. Do not add per-search or per-vacancy calls to the GeoNames service.
- This search policy does not relax the location eligibility rules, infer missing locations, or change the shared pre-persistence gate.

## Decision record — ATS adapter expansion (8 November 2026)

- Greenhouse has been exercised end to end from vacancy extraction through publication to Thungatha, as confirmed by the user. Retain it as the reference adapter and record the exact test evidence in its milestone when available.
- Expand M4 beyond Workday. Implement and validate every ATS already listed in `backend/registry/ats-adapter-registry.json`: Workday, Lever, Breezy HR and Ashby, using the shared adapter contract and the existing company/source workflow.
- Revisit companies and sources already stored in Scout through their configured adapters. Re-extraction must be idempotent and must not create duplicate employers or vacancies.
- `placement_partner` remains a separate recruitment/staffing pipeline, not a direct-employer ATS adapter. Evaluate it separately and do not count agencies toward direct-employer coverage.
- Do not claim an adapter is supported until its public retrieval method, source relationship, access constraints, response completeness and representative live extraction are verified. If a platform cannot be accessed reliably or permissibly, record the limitation rather than fabricating support.
- Docker containerisation is a final packaging milestone after the full application and worker pass local verification. One backend image should support separate API and worker commands; no database container is required.

## Decision record — dual-channel employer discovery (3 November 2026)

The discovery strategy is clarified to address low unique-employer yield from ATS-only job extraction:

- This historical employer-discovery decision concerned the geographic focus of employer discovery at that time; it does not limit the South Africa-wide vacancy catalogue established by the 8 December 2026 decision.
- Add a separate ATS-footprint discovery channel to find candidate employer/board pairs for Greenhouse, Workday, Lever, Breezy HR and Ashby.
- Treat ATS identifiers and third-party directories as leads. The employer's official website must support the claimed relationship before the source is configured.
- Report unique employer coverage separately from boards found and vacancies extracted. Do not optimise for job count at the expense of employer diversity.

This is a discovery strategy clarification, not approval to bypass source restrictions, use paid datasets, or treat all listed ATS adapters as production-ready.

## Registry responsibilities and data boundaries (3 November 2026)

The initial registry is split into two files because adapter definitions and employer/source mappings are independently maintained concepts:

- `backend/registry/ats-adapter-registry.json` describes reusable adapter definitions: adapter key, implementation status, retrieval method, known capabilities, required configuration fields and adapter-level constraints.
- `backend/registry/employer-source-registry.json` describes organizations and their recruitment sources: employer identity, organization classification, official careers entry point, source-to-employer mapping and adapter-specific configuration.

The adapter registry must not contain employer-specific board identifiers or company details. The employer/source registry must not become a copy of generic adapter capabilities. Adapter code should consume employer-specific configuration from the registry rather than hardcoding board slugs, tenants or site identifiers.

### Technical evidence boundaries

Keep these claims independent:

1. Employer identity and organization classification are company details supplied or confirmed during manual registration.
2. Vacancy relevance is evaluated from each vacancy's location evidence, not the employer's headquarters or physical presence.
3. Source URL and adapter configuration identify the retrieval endpoint.
4. Technical retrieval method, adapter capabilities and operational constraints are recorded for engineering and diagnostics.

A source inspection or successful retrieval is technical information, not an additional company-registration or activation step.

Unknown capabilities and unverified claims must remain explicitly unknown or pending. Do not infer a capability because an endpoint appears plausible or because one request succeeded. The current registry entries are an initial working dataset; their presence does not mean M1 persistence, schema validation, production readiness is complete.

### File naming and responsibility

Every file has one clearly defined primary responsibility. Names should state that responsibility clearly and specifically without becoming unnecessarily long. Split independently maintained concepts; do not split a cohesive concept into many files merely to avoid a longer name.

## Decision record — v1 implementation baseline (3 November 2026)

V1 covers the ATS/career-platform catalogue recorded in the adapter registry: Greenhouse, Workday, Lever, Breezy HR and Ashby. Greenhouse is the proven reference flow; the remaining four are to be implemented and validated through the common adapter contract. Recruiter self-service remains out of scope. The private React admin interface is required in v1; it is not a public job-search frontend.

### Product workflow

- The employer is the primary management entity. An employer can have multiple independent recruitment sources; vacancies retain employer and source provenance. Only deliberately registered employers exist in Scout.
- Add Company is URL-first. The administrator pastes a careers/ATS URL; the backend detects the ATS, inspects the source and extracts employer metadata where reliable. The administrator adds the company directly. This act is the inclusion decision; no further approval is required.
- Manual ATS selection is a fallback and override. V1 target support includes Greenhouse, Workday, Lever, Breezy HR and Ashby, subject to verified public retrieval methods, source restrictions and representative live tests.
- Adding an employer to an existing adapter is configuration-driven and must not require employer-specific adapter code. A new ATS may require one new adapter implementation.
- Adding a source to an existing employer must not create a duplicate employer. Archiving a source must not remove its employer or other sources.
- There is no employer/source approval workflow. Vacancy publication is controlled only by deterministic vacancy-quality and geographic rules.

### Technical ownership — historical proposal superseded by the implementation stack lock

- Frontend: React + TypeScript + Vite + Tailwind CSS v3.
- Backend: FastAPI (Python) HTTP API with separately executable scheduled/background processing. Keep it provider-portable; hosting is deferred until local implementation is verified.
- Operational persistence: a dedicated Scout Supabase PostgreSQL project. Python owns business rules and authoritative writes; the React client calls the protected backend API.
- Publishing: qualifying records go idempotently to the existing Thungatha Supabase integration. Scout operational state remains separate.
- Keep the application as a simple frontend, backend and database architecture. Do not introduce microservices or provider-specific runtime dependencies without an approved requirement.

### Adapter behavior

- Greenhouse uses its documented public Job Board GET API for a known board token. It is board-specific, not a global customer directory.
- Workday uses observed public careers-site CXS JSON endpoints. This is undocumented behavior, not a guaranteed public API. Parse host, tenant and site separately and validate each board.
- For https://myhcm.wd3.myworkdayjobs.com/digioutsource, expected values are host myhcm.wd3.myworkdayjobs.com, tenant myhcm and site digioutsource. Do not confuse tenant and site.
- One Workday adapter may contain explicitly tested compatibility strategies. Never create one adapter per employer or speculative strategies without evidence.
- A source test reports retrieval capability and meaningful vacancy data; it is operational feedback, not an activation requirement. Distinguish empty, not-found, blocked, rate-limited, malformed, partial and transient outcomes.
- Adapter definitions remain separate from employer-specific source configuration. Never hardcode board tokens, tenants or site identifiers in adapter code.

### Employer identity and logos

- Prefer authoritative ATS board metadata, then official careers-page metadata/structured data and validated public board response metadata. A Workday job payload may provide evidence but is not guaranteed to exist or contain the employer name.
- Never infer a company name solely from a URL slug. Ask for administrator confirmation/input when extraction is uncertain.
- Logo retrieval is best-effort: verified ATS image, official employer website, separately evaluated provider, then admin upload/replacement. Do not depend on the retired Clearbit Logo API. Store logo source/attribution; missing logos never block registration.

### Persistence and lifecycle

- Core records: employers, employer_sources, vacancies, vacancy_versions, extraction_runs and review/audit records.
- Enforce source-scoped external identity with a unique constraint on (source_id, external_job_id). Use normalised SHA-256 fingerprints to detect meaningful content changes.
- Keep vacancy lifecycle separate from review/publication state. Preserve the latest extracted version separately from the approved/published version. Changed content creates a version and may require review; it must not silently overwrite an approved version.
- Extraction runs record start/end, outcome (success/partial/failed), duration, jobs found/added/updated/expired, pagination/completeness and sanitised diagnostics.
- Source extraction outcome and computed health (unknown, healthy, warning, failed) are operational diagnostics only. They do not determine whether a registered source is included in extraction.
- Failed or incomplete runs must not expire vacancies. Expiry requires a sufficiently complete successful inventory comparison.
- Archive employers and sources rather than physically cascading deletion through vacancy and extraction history. Preserve audit records.

### Admin v1

Navigation: Dashboard, Companies, Vacancies and Review Queue. Source health, tests and extraction history are embedded in Company Details. Add Company is URL-first, detects the ATS, supports manual override, previews metadata and requires confirmation. Company name is not routinely typed; manual entry is a fallback. Company operations include edit, add source and delete. The user has specified deletion as the only company-management action beyond editing company details.

### Initial acceptance target

Register a Greenhouse board and the DigiOutsource Workday board through the admin UI, confirm extracted employer metadata, test retrieval, view real vacancies and manage employer/source records. New employers using either supported adapter require configuration only, not backend code changes. This is a target, not a claim that the current repository already implements it or that live integrations have passed.

## Decision record — autonomous ingestion and isolated Scout persistence (3 November 2026)

This decision supersedes conflicting v1 implementation statements above and in older planning documents.

### Product operating model

- Scout is designed to operate unattended after an administrator manually registers a company and its source.
- The administrator's normal responsibility is to add a company and its official careers/ATS URL. Manual addition is the inclusion decision; there is no separate confirmation or activation.
- Scheduled extraction, normalisation, deterministic quality validation, deduplication, lifecycle reconciliation and publication run automatically.
- Routine vacancy-by-vacancy human approval is removed. It is not a release prerequisite for every vacancy.
- Vacancies that pass the configured deterministic publication gates are automatically eligible for idempotent publication to Thungatha.
- Exceptions are placed in an exception-review queue. Examples include missing or malformed application URLs, insufficient job details, ambiguous employer/source attribution, uncertain Cape Town relevance, possible duplicates, suspicious or malformed content, and materially changed content that cannot safely be assessed automatically.
- Admins can inspect exceptions and operational diagnostics, correct permitted vacancy fields, and delete a company. There is no employer/source approval, rejection, activation, deactivation or permission workflow.
- AI may assist with extraction or classification, but cannot override hard validation gates or invent evidence. Low-confidence AI output is an exception, not an automatic approval.
- Every automatic publish, rejection, suppression and exception decision must persist a reason, rule/version, evidence references and timestamps.

### Publication quality gates

A vacancy may auto-publish only when:

1. A stable source-scoped vacancy identity exists.
2. Required fields are present: meaningful title, employer identity, useful description, credible South African work location, and a working/recognised application destination.
3. Location and initial Cape Town scope are supported by evidence; unknown location is not silently treated as Cape Town.
4. It is not a confirmed or unresolved high-confidence duplicate.
5. Freshness and lifecycle checks pass without treating a failed/partial extraction as evidence of removal.
6. The record passes content safety, URL and schema validation.
7. The publishing payload matches the Thungatha contract and the idempotency key is stable.

Records failing a hard gate are suppressed/rejected with a reason. Records with uncertainty that cannot be resolved deterministically go to exception review. A successful ATS retrieval is not, by itself, proof that a vacancy should be published.

### Persistence and hosting decision

- Scout operational persistence is a dedicated Supabase project using PostgreSQL, separate from Thungatha's existing Supabase project.
- Thungatha's existing Supabase project remains the destination for approved/qualified public-facing records only.
- Raw, incomplete, rejected, exception and extraction-history data remain in Scout and are never copied wholesale into Thungatha.
- Scout's database schema and credentials are isolated from Thungatha's. The backend owns all writes and business rules; the React browser client never receives a service-role key.
- Azure Table Storage and a Scout PostgreSQL database hosted in Azure are not v1 requirements. Do not provision Azure storage or databases unless a later cost/technical review explicitly changes this decision.
- Frontend: React + TypeScript + Vite, hosted on Vercel.
- Backend: FastAPI (Python) HTTP API with separately executable scheduled/background processing. Keep the backend provider-portable; hosting is deferred until local implementation is verified.
- The current Azure for Students credit is exhausted. Do not upgrade the subscription, create paid Azure resources or assume Azure free allowances will cover persistent storage/compute without a verified cost calculation and explicit user approval.
- Supabase Free may be used for development and a low-volume pilot only after checking current limits, inactivity pausing, backup and production reliability implications. Plan a paid tier or alternative before production depends on uninterrupted service.

### Data retention and storage discipline

- Keep the Scout database focused on structured operational records and the latest meaningful vacancy versions.
- Avoid storing full HTML/page snapshots by default. Retain raw evidence only where it materially supports audit/debugging and apply a bounded retention policy.
- Do not create a new vacancy version for unchanged content.
- Keep extraction run summaries and exception/audit evidence; define retention/archival rules before volume grows.
- Publishing to Thungatha is a one-way, validated, idempotent integration. Scout retains its own operational history.

### Superseded decisions

The following earlier statements are no longer current: Azure Table Storage as mandatory operational persistence; PostgreSQL operational storage hosted as part of the prior Azure-first plan; routine human approval of every vacancy; and a rule that only human-approved vacancy versions can publish. Superseded technical proposals have been replaced in this document with the current React/Vite and FastAPI stack so implementation agents encounter one unambiguous architecture.

## Decision record — implementation stack lock (3 November 2026)

Approved implementation stack: FastAPI backend; React + TypeScript + Vite + Tailwind CSS v3 frontend; Supabase Auth for admin identity. The browser uses only the Supabase URL and publishable/anon key. Backend authorization must independently validate Supabase access tokens and enforce admin permissions. Dedicated Scout Supabase PostgreSQL remains the operational database target; no project was provisioned by this decision. Backend hosting, worker scheduling provider, ORM and migration tooling remain open decisions. No paid resources, hosting, deployment or subscription changes are authorised by this stack decision.

## Decision record — single-admin authentication and deferred hosting (4 November 2026)

### Admin authentication

- Use Supabase Auth for the private Scout admin.
- Only the administrator's explicitly configured email address is permitted to sign in.
- Public registration/sign-up is disabled; there is no public account creation or user onboarding.
- Enforce the email allowlist on the backend for every protected operation. Frontend route guards are only a user-experience measure and are not an authorization boundary.
- The backend independently validates Supabase access tokens and rejects authenticated users whose email is not the configured administrator address.
- Keep the allowlisted email in deployment configuration, not hardcoded in source. Do not expose service-role credentials in the browser.
- Multi-user roles and broader authentication workflows are future scope and are not part of v1.

### Hosting and deployment

- Hosting provider selection is deliberately deferred until the application is implemented and its local functionality has been verified.
- Continue local-first development with a provider-portable FastAPI backend and separately executable scheduled/background processing.
- Do not add provider-specific SDKs, deployment manifests, hosting services or paid resources solely in anticipation of a hosting choice.
- Before release, evaluate the completed application's actual runtime needs, scheduled workload, scraping dependencies, reliability, deployment effort and total cost. Confirm that the chosen provider can run both the HTTP API and unattended processing before committing to it.
- Frontend and backend hosting are separate concerns. The React admin can be deployed independently; the backend hosting decision must account for API execution and automation.
- No hosting provider, paid plan, subscription change or deployment is approved by this decision.

## Decision record — permanent company deletion (5 November 2026)

The administrator has explicitly selected permanent company deletion instead of archival for the Companies screen. This supersedes the earlier instruction to archive employers rather than physically delete them.

- The delete action must clearly identify the company and require explicit confirmation.
- Confirmed deletion removes the employer, its registered sources, extraction-run history and collected vacancies from Scout. Database foreign-key constraints must still be respected; a failed delete must be reported rather than partially completed.
- A deleted company is not recoverable through the UI. If deleted by mistake, the administrator must register it again and re-verify its official sources.
- The confirmation must disclose that linked operational history and vacancies are also deleted.
- This is a deliberate data-retention trade-off: Scout loses the prior extraction and vacancy history for that employer. Do not describe this action as archive or soft delete.

## Decision record — South Africa vacancy persistence boundary (5 November 2026)

The supported vacancy catalogue is South Africa-wide. This supersedes earlier Cape Town-only vacancy relevance and publication statements.

- Employers are managed independently of vacancies. An employer may remain registered and visible with zero currently qualifying South African vacancies.
- A vacancy is persisted only when its location evidence identifies South Africa, a South African province, or a recognized South African city/region.
- Remote vacancies are not eligible. Any explicit remote designation excludes the vacancy, regardless of geographic wording.
- Missing, ambiguous, or non-South-African location evidence is not persisted as a normal vacancy. It must not enter the published catalogue.
- The geographic gate runs before database upsert, not only in the admin UI or publication stage.
- Existing out-of-scope vacancy rows are removed by migration 0005. Employer and source records are retained.
- Location matching is deliberately conservative. False negatives should be reviewed and the allow-list expanded with evidence; unknown locations must not be assumed South African.
- This rule applies to every adapter through the shared persistence boundary. Adapter-specific checks may add validation but must not weaken it.
- The admin South Africa filter is a view over the already-qualified vacancy catalogue, not a substitute for ingestion validation.

## Decision record — export location scope (6 November 2026)

- Vacancy export defaults to `south_africa`, matching the South Africa-wide persisted vacancy catalogue.
- Export accepts the same location scopes as the admin vacancy view: `cape_town`, `western_cape`, and `south_africa`.
- The selected scope filters the export query itself, including its total count and returned page. Changing the admin location filter must be reflected when the corresponding export is requested.
- `all` remains an accepted compatibility value and does not add a geographic predicate; ingestion already limits the persisted catalogue to South African vacancies.
- This is an export/read-scope decision only. It does not change the South Africa ingestion boundary or delete broader South African records.

## Decision record — Greenhouse office-level location mapping (6 November 2026)

- When a Greenhouse vacancy has a broad country/province location label and one or more specific office names, Scout uses the office names as the primary location evidence instead of displaying the broad label.
- Generic operational suffixes such as DC, Office, Hub, Distribution Centre, Cross Dock Facility, Facility and Warehouse are removed from the display location when a place name precedes them. Equivalent office labels such as "Cape Town DC" and "Cape Town Office" therefore resolve to the same display location, "Cape Town".
- Distinct office locations remain distinct; this mapping does not choose one arbitrarily when multiple places are attached to a vacancy.
- A specific job-level location is retained when it is already more precise than a broad office label.
- Original Greenhouse location, department and office objects remain in `raw_payload` for traceability.
- This is source-field prioritisation and display normalization, not a general geocoder. It must not infer a city from employer headquarters or unrelated description text. Unknown or ambiguous office labels require a later evidence-based resolution step.

## Decision record — vacancy freshness date priority (6 November 2026; superseded 4 December 2026)

The original source-update-first rule below was superseded because it treated the update timestamp as unconditionally authoritative. The current conditional rule is recorded in the 4 December 2026 decision below. Do not implement this historical rule.

- Historical rule: use `source_updated_at` first, then `published_at` as fallback.
- Preserve `published_at` and `source_updated_at` independently. Updating freshness must never overwrite the original publication timestamp.

## Decision record — conditional vacancy freshness evaluation (4 December 2026)

- `published_at` is the primary date and must be evaluated first.
- If the publication date is within the inclusive 35-day freshness window, use it as the effective date. Do not replace a recent publication date with an update timestamp.
- If the publication date is older than 35 days, inspect `source_updated_at`. Use the update date only when it is within the inclusive 35-day window. If the update date is also old or missing, the vacancy remains stale and the publication date remains the effective displayed date.
- If `published_at` is missing or invalid, use a valid `source_updated_at` as the fallback. If both are missing or invalid, classify the date as unknown and preserve the existing unknown-date admission behavior.
- Some sources expose a publication date but no update date. In that case, the publication date remains authoritative; do not reject the vacancy merely because the source has no update field.

Decision examples (35-day window):

| Publication date | Update date        | Result                                         |
| ---------------- | ------------------ | ---------------------------------------------- |
| Recent           | Missing or old     | Fresh; use publication date                    |
| Old              | Recent             | Fresh; use update date                         |
| Old              | Missing or old     | Stale; keep publication date as effective date |
| Missing          | Recent             | Fresh; use update date as fallback             |
| Missing          | Missing or invalid | Unknown; preserve unknown-date handling        |

- Never substitute `first_seen_at`, `last_seen_at`, `last_checked_at` or other Scout observation timestamps. They describe Scout's observation activity, not the employer's advertisement date.
- Preserve `published_at` and `source_updated_at` independently. Never overwrite the original publication timestamp with an update timestamp.
- The same conditional selection rule must be used by recurring-extraction admission, admin freshness display, age filters and dashboard freshness metrics.
- Admin freshness bands: 0–7 days green (Fresh), 8–14 days yellow (Recent), 15–30 days amber (Aging), and over 30 days red (Stale).
- Freshness is an activity signal, not proof that a vacancy remains open or that an employer has not hired. Age alone must not expire, remove, or suppress a vacancy.
- Show the selected timestamp's date and relative age in the vacancy list and detail header.

## Decision record — twice-daily vacancy extraction window (8 November 2026)

- Replace the earlier eight-hour vacancy extraction cadence with two scheduled starts per day: 06:00 and 18:00 South African time (`Africa/Johannesburg`).
- Each scheduled run has a maximum duration of one hour, ending no later than 07:00 or 19:00 respectively.
- One hour is a ceiling, not a required runtime. The worker exits as soon as its assigned work is complete; a 15-minute or 30-minute run is successful when all assigned work has completed.
- Do not pad, sleep, or otherwise force a run to consume the full hour.
- Prevent overlapping executions. If a run reaches the one-hour limit, record it as timed out/partial as appropriate and preserve completed per-source progress. Never treat a timeout or incomplete inventory as evidence that vacancies have disappeared.
- This is the initial operating schedule; actual runtimes and source coverage will be measured after the complete extraction workflow is implemented and tested. The schedule and maximum duration remain configurable.

## Decision record — expanded ATS and career-platform coverage (8 November 2026)

The earlier five-platform M4 scope is superseded by the research catalogue in `docs/ATS-PLATFORM-RESEARCH.md` and `backend/registry/ats-adapter-registry.json`.

- Keep all researched platforms and candidate employer sources in scope. Implementation difficulty changes sequencing, not employer eligibility or discovery coverage.
- First-wave priorities are Ashby, Lever, Teamtailor RSS, Personio XML, Recruitee XML and Workable's documented public careers endpoint. Greenhouse remains the proven reference adapter and receives reliability/evidence closure.
- Second wave: SmartRecruiters, BambooHR and Breezy HR. Third wave: Simplify.hr, eRecruit/Neptune investigation, Zoho Recruit and SAP SuccessFactors. Workday is deferred from active investigation and implementation until further notice.
- Placement Partner remains in scope as a separate recruitment-agency source pipeline. Validate redirect chains and final candidate destinations; accept redirects only when they preserve the exact vacancy/application journey.
- JobAdder is partner/customer-authorised unless a separate public source is verified. Leaply is a discovery lead, not a confirmed public ATS adapter.
- Personio and Workable are added candidates beyond the original supplied list because research found useful public vacancy retrieval routes.
- Company names supplied as ATS examples remain discovery leads until the employer's own careers page establishes the platform relationship. A company may have multiple sources and multiple ATS platforms.
- Do not use undocumented endpoints as if they were vendor-supported APIs. Record access method, source evidence, field completeness, redirect behavior and operational limits separately.
- The research ranking is an implementation-effort estimate, not a market-share ranking. High-value difficult sources must not be excluded; move them into the hard-source backlog and revisit based on employer coverage.

## Decision record — first-wave employer test cohort and Workday deferral (8 November 2026)

- The first-wave research cohort is Ashby, Lever, Teamtailor, Personio, Recruitee and Workable. Greenhouse remains the already-implemented reference adapter and is not part of this new research cohort.
- Company names and career-page URLs for at least three candidate employers per first-wave ATS are recorded in `backend/registry/ats-adapter-registry.json`, `docs/ATS-PLATFORM-RESEARCH.md` and the strict JSON test-target file.
- These company URLs are research targets, not proof that the proposed public endpoint/feed is enabled or that extraction has succeeded. Verify the actual career page, redirects, network requests, listing/detail retrieval, pagination and vacancy-specific application URL for each employer.
- Workday is deferred from active research, implementation and test-target lists until further notice. Its previous CXS research is retained only as historical context; do not allocate current M4 work to Workday unless the user reactivates it.
- Greenhouse is excluded from the new company cohort because its adapter is already implemented; outstanding Greenhouse reliability/acceptance work remains tracked separately.

## Decision record — strict ATS target registry and checkpointed M4 delivery (8 November 2026)

- The machine-readable employer/ATS test cohort is maintained as strict JSON in `docs/ATS-EMPLOYER-TEST-TARGETS.json`. Do not use JSONC or comments in machine-readable JSON files; explanatory notes belong in Markdown.
- M4 must be delivered through the individual checkpoints in `milestones/M4-ATS-ADAPTER-EXPANSION.md`, not as one large implementation attempt.
- Ashby is the first new adapter to investigate. The first next-chat task is M4-C01 investigation only; no application code changes until the evidence and design have been reviewed.
- Greenhouse is the implemented architectural reference. Inspect its URL parsing, adapter contract, HTTP retrieval, response mapping, extraction orchestration, API route, registry configuration and tests. Reuse responsibilities and shared pipeline boundaries where appropriate, but do not copy provider-specific behavior blindly.
- Every handwritten source-code file and test remains at or below 100 physical lines. Separate URL/config validation, provider transport, response mapping, extraction orchestration, persistence and API routing by single responsibility.

## Decision record — simplified company/source workflow (9 November 2026)

This decision supersedes all earlier statements in this document requiring employer approval, source verification, source permission checks, Cape Town presence, or vacancy approval.

- Admin registers a company and its careers/ATS source. No company approval status, source verification status, permission status, evidence workflow, or approval queue is required.
- Greenhouse and Lever URL registration must detect the ATS and derive the board configuration from the URL. Registration must work for companies not present in a predefined employer registry. Adding an employer to an implemented ATS must not require employer-specific adapter code.
- Employer headquarters/country and Cape Town presence do not determine vacancy relevance. Assess each vacancy using its own job-location data.
- South Africa is the default vacancy scope. Only vacancies located in South Africa may be exported/published to Thungatha. This is a vacancy-location rule, not an employer-location rule.
- Admin company actions: permanently delete a company. Deletion removes its dependent Scout sources, extraction runs, and vacancies.
- Admin vacancy action: archive a vacancy. Do not introduce per-vacancy approval or verification.
- Keep source inspection/preview and extraction history as operational tools; they are not approval workflows.
- Keep adapter-specific retrieval inside adapters and shared ingestion, location filtering, deduplication, and export behavior in shared services.

## Superseded decision record — South African employer coverage and Scrapy crawling (11 November 2026; crawler choice superseded 12 November 2026)

The previous international-first ATS expansion order is superseded. Platform and adapter priorities must be based on verified unique South African direct-employer coverage, vacancy relevance, reliable public retrieval, completeness and maintenance cost.

- Greenhouse remains the proven reference adapter. Existing Greenhouse, Lever and Teamtailor work is preserved; this decision does not remove accepted integrations.
- Promote SAP SuccessFactors to the first enterprise investigation wave, using Sanlam and Capitec Bank as employer leads supplied by the user. Sanlam's existing registry evidence is historical/variable and both current career portals and retrieval behavior must be reconfirmed before implementation claims are made.
- Investigate Workday and Oracle Recruiting Cloud alongside SAP SuccessFactors. Also investigate locally relevant career platforms identified in the current research: Simplify.hr, eRecruit, BambooHR, Breezy HR and Workable. Oracle Taleo and SmartRecruiters remain secondary candidates pending employer coverage evidence.
- These are investigation candidates, not assertions of current platform usage, public API availability or permission to crawl.
- Use Scrapy for bounded public careers-page discovery, platform fingerprinting and generic public HTML/JSON extraction. Route known supported ATS sources to their existing adapters; do not duplicate their retrieval. Use Playwright only when network inspection shows browser execution is genuinely required and no suitable public endpoint is available.
- Scrapy Cloud (Zyte) is a candidate execution environment via the GitHub Student Developer Pack. Verify the current offer, eligibility, usage limits and scheduling/retention before relying on it. Keep local execution and provider portability.
- Crawlers use Scout's existing backend, PostgreSQL persistence, normalized vacancy contract, quality gates and publication ledger. No second database and no direct writes to Thungatha.
- Preserve company-first registration, access restrictions, robots/terms, bounded concurrency, failure/completeness semantics and the current South African vacancy export rule.
- The detailed implementation is in `docs/CAREER-PAGE-CRAWLER-IMPLEMENTATION.md`; the active M4 roadmap is M4-SA in `IMPLEMENTATION-PLAN.md`.

## Decision record — Crawlee and dual-provider AI architecture (12 November 2026)

The 11 November Scrapy decision is superseded by this explicit user-approved decision. Use **Crawlee for Python** as the careers-page crawling framework. This is a framework choice, not approval to use Apify-hosted infrastructure or any paid service.

- Crawlee is the bounded discovery and generic public-page retrieval layer. Start with HTTP crawling; use its Playwright integration only when evidence proves a browser is required and no suitable public endpoint exists.
- Existing ATS adapters remain authoritative for known platforms. Crawlee fingerprints and routes known ATS sources to their existing adapters; it must not scrape the same board through a parallel generic path.
- Generic HTML/JSON/feed parsing is reserved for public non-standard careers pages with no suitable existing adapter.
- Crawl output enters Scout's existing normalized vacancy contract, persistence, quality/lifecycle, exception and publication pipeline. No second database or direct Thungatha writes.
- Keep crawling bounded by domain scope, depth, requests per run, concurrency, response size, timeouts and retries. Respect robots.txt, terms, access controls and rate limits. No login/CAPTCHA bypass or evasion. Partial/failed crawls cannot expire vacancies.
- Gemini and Groq are the two replaceable AI providers behind one small interface. Deterministic extraction runs first; AI is reserved for difficult description structuring and genuinely ambiguous extraction/classification. Use a primary provider with optional failover, not duplicate calls to both providers on every vacancy.
- Cache validated AI output by content/input hash plus prompt/schema version. Bound input/output, latency and retries. Validate structured output; low-confidence/malformed results remain unresolved or enter exception handling. Preserve original source content.
- AI cannot invent evidence, approve employers/sources, change stable identity or lifecycle, override hard quality gates, or publish. API keys stay server-side as SecretStr environment settings.
- AI and crawler are opt-in via configuration until local credentials, models and smoke tests are completed. Crawlee/Playwright and AI SDKs are declared as optional backend dependency groups.
- No hosted crawler, Apify account, recurring cloud workload or paid usage is approved. Hosting remains deferred pending measured workload and explicit cost review.

The detailed design and M4-SA-A/AI-enrichment delivery sequence are maintained in `docs/CAREER-PAGE-CRAWLER-IMPLEMENTATION.md`.

## Decision record — Zyte Scrapy Cloud hosting approval (12 November 2026)

The user confirmed an active GitHub Student Developer Pack benefit for Zyte Scrapy Cloud: one free forever unit with unlimited crawl time and 120-day data retention. Zyte is approved as the target host for the Scout crawler, subject to implementation and deployment acceptance. This uses the user's student entitlement; it does not authorize paid upgrades, additional units, Zyte API usage charges, or other paid services.

- Keep Crawlee for Python as the crawler framework and retain the existing Scout ATS adapters and ingestion pipeline.
- Package the Crawlee worker as a standalone Python script inside the minimal Scrapy-compatible project structure required by Scrapy Cloud. Scrapy is a deployment compatibility wrapper, not a replacement crawler or a second ingestion pipeline.
- The worker must call the existing Scout application services and persist through the dedicated Scout database. It must not treat Zyte job storage as the operational database or write directly to Thungatha.
- Add the Scrapy Cloud project/deployment files only alongside the implemented worker. Validate dependency installation, Python/runtime compatibility, secrets configuration, bounded execution, graceful shutdown, one-unit resource limits, job logs/outcomes and scheduled execution before enabling a recurring job.
- Keep the API hosting decision separate. Zyte is approved for the crawler worker only, not the FastAPI API or frontend.
- The free student entitlement is not a reason to bypass robots.txt, source terms, rate limits, access controls or the existing one-hour maximum run policy.

Official Zyte documentation confirms that Scrapy Cloud can run standalone Python scripts declared in a Scrapy project's `setup.py`, while the deployed package still needs to be a Scrapy project. The Crawlee-on-Scrapy-Cloud compatibility therefore remains a deployment checkpoint to prove, not a claim that deployment has already succeeded.

## Decision record — Workable, Workday and SuccessFactors sequence (12 November 2026)

The user approved the next platform sequence: **Workable first, Workday second, then SAP SuccessFactors investigation**. This supersedes earlier adapter ordering and the 8 November Workday deferral. It does not remove existing adapters or historical evidence.

- Workable is the next implementation target. Use Workable's documented unauthenticated public careers endpoint `https://www.workable.com/api/accounts/{slug}?details=true`. Follow redirects with a strict bound, distinguish the application-form URL from the job-page URL, and validate vacancy completeness and exact destinations against South African employer boards. Do not use or imply access to the authenticated customer SPI API.
- Workday is reactivated as the second implementation target. Its observed public CXS JSON route is undocumented. The adapter must parse host, tenant and site independently, support bounded pagination and detail retrieval, and prove reusable behavior across employers. Old Mutual is the first test target; Pick n Pay remains unverified until its official board mapping is confirmed.
- SAP SuccessFactors is investigated after Workable and Workday, initially using Sanlam and Capitec Bank as employer leads. Do not assume that all SuccessFactors career sites share one endpoint or configuration. Use Crawlee HTTP-first to inspect each employer's current official public careers site, redirects, sitemaps, structured JobPosting data, embedded JSON and public network requests. Use bounded Playwright only when the HTTP response is insufficient and browser access is permitted.
- Store employer-specific retrieval profiles and verified board identifiers in `backend/registry/employer-source-registry.json`, not in adapter code. Build one reusable SuccessFactors adapter only if multiple employers demonstrate a stable common public retrieval pattern. Otherwise use the generic Crawlee careers-page path with explicit per-employer configuration; do not create one bespoke adapter per company.
- Do not build a new integration around SAP's retiring legacy RSS/XML career-site response. Respect robots.txt, terms, access controls and rate limits; do not bypass login walls or CAPTCHAs.
- All extracted records continue through the existing adapter contract and shared Scout persistence, normalization, deduplication, quality, lifecycle, exception and publication pipeline. No second database or direct Thungatha writes.

The sequence prioritises measurable South African employer coverage and reusable retrieval over adapter count. Platform association, public access, vacancy completeness and production readiness remain separate technical claims requiring evidence.

## Decision record — first deployment scope and Heroku hosting (15 November 2026)

This decision narrows the first production release to a secure, manually operated Scout workflow. It supersedes the earlier assumption that scheduled extraction must be implemented before hosting, and supersedes Zyte Scrapy Cloud as the selected first-deployment worker host. It does not remove the future scheduler requirement or the Crawlee implementation.

### First-deployment priorities

1. **Manual extraction reliability:** retain the existing admin-initiated retrieval workflow. Verify that an administrator can trigger retrieval, that the existing extraction pipeline completes and persists run outcomes and vacancies correctly, and that partial/failure states are visible. Manual extraction is the required operating mode for the first deployment.
2. **Security hardening:** before public deployment, review every API route and ensure all admin operations require backend-enforced administrator authorization. Keep the vacancy export machine credential separate from browser/admin authentication. Validate CORS, production environment configuration, secrets handling, request boundaries and error responses. Resolve the crawler's redirect-hop/SSRF risk before enabling arbitrary user-supplied career-page crawling in production.
3. **Single-admin authentication:** complete and verify Supabase Auth for the one configured administrator email. Disable public sign-up. The backend must independently validate access tokens and enforce the email allowlist on every protected admin operation; frontend route guards are not authorization.
4. **Initial hosting and release:** deploy the React/Vite frontend to Vercel and the FastAPI backend to Heroku. Use Heroku's Python deployment path initially; do not make Docker a prerequisite. Keep the backend provider-neutral and keep Scout Supabase and Thungatha Supabase separate. Verify production login, manual retrieval, persistence, vacancy views and protected export end to end before accepting release.

### Explicitly deferred after first hosting

- Automated scheduling is not a first-deployment requirement. Keep the target schedule of 06:00 and 18:00 Africa/Johannesburg, maximum one hour per run, as the future operating target. Do not configure recurring jobs until the scheduler/worker has been implemented, tested and explicitly accepted.
- Broader ATS expansion, additional crawler coverage, AI enrichment, automated lifecycle reconciliation and other unfinished product capabilities continue after hosting according to the implementation plan. Do not represent them as production-ready merely because the API is deployed.
- Docker remains a later packaging/portability milestone. Add one backend image supporting separate API and worker commands only when there is a demonstrated need or before a later provider migration; no database container is required.
- Zyte Scrapy Cloud is no longer the first-deployment worker host. Preserve the Crawlee framework and its provider-neutral worker design. Reconsider Zyte only if a later measured workload or deployment requirement justifies it. This does not authorize paid Zyte usage.
- Heroku is the selected initial backend host, not a permanent lock-in. Keep provider-specific deployment concerns outside core application services. Verify current student credit eligibility and projected cost before provisioning; no unapproved paid plan upgrade or additional spend is authorized.

### First-release acceptance boundary

The first release is accepted only after manual retrieval works in the deployed environment, all admin routes are protected server-side, the single-admin sign-in flow is verified, secrets are configured only in hosting environment settings, the frontend can reach the backend through production CORS, and the critical production workflow is exercised successfully. Scheduler acceptance is explicitly excluded from this first-release gate.

## Decision record — first-class AI strategy across Thungatha and Scout (20 November 2026)

### Objective

AI must be a meaningful product capability in both Thungatha and Thungatha Scout, rather than a marketing label or an optional future experiment. Each application must expose useful AI-assisted workflows, while ordinary deterministic application behavior remains reliable when AI providers are unavailable or disabled.

This is an approved product direction. It does not claim that the integrations below are already implemented or enabled.

### AI technology roles

| Technology    | Role                                                                                           | Thungatha                                                                           | Thungatha Scout                                                                                                                  |
| ------------- | ---------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| Google Gemini | Primary hosted AI provider                                                                     | Job-fit analysis (CV against vacancy), CV improvement and career-related assistance | Difficult career-page extraction, job-description structuring, vacancy classification and ambiguous-data resolution              |
| Groq          | Alternative hosted AI provider and optional fallback                                           | Alternative/fallback for supported AI assistance                                    | Alternative/fallback for extraction, classification and normalization                                                            |
| Ollama        | Local model runtime for development and testing                                                | Test AI integration locally before using a hosted provider                          | Test extraction prompts, structured JSON output and classification locally                                                       |
| Qwen 3.5 4B   | Initial local model candidate, run through Ollama                                              | Local testing of Thungatha AI workflows                                             | Local testing of Scout extraction and normalization workflows                                                                    |
| Camber        | Candidate cloud agent/workspace and compute environment; not assumed to be an LLM API provider | Potential future workspace for AI experiments or heavier processing where useful    | Assist company/job discovery and crawler work by analysing crawler results, testing extraction workflows and processing datasets |

### Application responsibilities

**Thungatha**

- Analyse how well a user's CV aligns with a selected vacancy, explain the evidence behind the assessment and identify missing or weak requirements.
- Suggest targeted CV improvements based on the user's actual experience and the selected vacancy; do not fabricate skills, qualifications or employment history.
- Provide relevant career-related assistance grounded in the user's supplied information and the vacancy context.

**Thungatha Scout**

- Use AI where public career pages are difficult to interpret or deterministic extraction is insufficient.
- Structure and clean vacancy descriptions while preserving source meaning.
- Classify vacancy content and help resolve ambiguous extracted fields, retaining the original source evidence and uncertainty.
- Support company/job discovery and crawler analysis through bounded Camber-assisted agent workflows when the environment is available and approved.

### Runtime and safety architecture

- Gemini and Groq are hosted provider implementations behind a small replaceable application interface. Configure one primary provider and an optional fallback; do not call both for every request.
- Ollama is a local inference runtime, not another hosted provider. Qwen 3.5 4B is the initial local model candidate, not a production model commitment.
- Camber is a separate agent/workspace/compute capability. Its exact APIs, model access, data handling, cost, retention and operational limits must be verified before integration. Do not treat it as a drop-in Gemini/Groq provider.
- Select the model/provider by task quality, structured-output reliability, latency, privacy, context limits and cost. Do not assume one model is suitable for every task.
- Cache repeatable enrichment by normalized input/content hash plus prompt and schema version. Bound input size, output tokens, timeout, concurrency and retries. Validate every structured response against a strict schema.
- Preserve source text and provenance. AI may propose extracted or normalized values, but it must not invent evidence or silently overwrite source facts.
- Deterministic code remains authoritative for URL handling, employer/source identity, deduplication, freshness, lifecycle transitions, hard quality gates, authorization, persistence and publication.
- AI cannot bypass a quality gate, determine vacancy expiry from an incomplete run, or publish a record by itself. Uncertain output must remain reviewable or fall back safely.
- Do not send unnecessary personal data from Thungatha CVs to providers. Minimize prompts and retain provider/model and validation metadata without logging secrets or unnecessary personal information.
- Local development must remain possible with Ollama/Qwen. Hosted providers are enabled only through explicit server-side configuration. Secrets must never enter frontend bundles or source control.

### Delivery and implementation status

1. Audit the existing Thungatha and Scout AI code, configuration, tests and provider SDK versions before implementing new integrations.
2. Build and test the provider abstraction and structured-output contract in Scout; verify Gemini and Groq independently with mocked tests and opt-in live smoke tests.
3. Integrate the local Ollama/Qwen workflow for prompt and schema development. Record model limitations rather than assuming parity with hosted models.
4. Implement Scout AI enrichment in bounded crawler/extraction stages and measure when it improves on deterministic extraction.
5. Define and implement Thungatha's user-facing AI workflows: job-fit analysis, CV improvement and career assistance.
6. Investigate Camber's supported agent/workspace interfaces, security boundaries, data handling, quotas and costs before selecting a concrete integration.
7. Record per-feature status (planned, implemented, locally tested, provider-tested, accepted) and evidence. Do not advertise a feature as available until its end-to-end behavior has been tested.

The backend currently contains optional Gemini/Groq dependency declarations and AI environment placeholders, with `AI_ENABLED=false` in the example configuration. These are scaffolding/configuration, not proof of a working AI feature. The initial local Qwen and Camber workflows also remain to be verified and integrated. No paid AI plan, recurring cloud workload or additional cloud spend is approved by this decision.

## Decision record — clarified AI development and hosted-runtime strategy (20 November 2026)

- **Local development/testing:** Ollama is the default and most-used inference runtime for both applications. Qwen 3.5 4B is the initial local model candidate.
- **Hosted development checks:** Gemini and Groq may be used occasionally for comparison and hosted-provider integration tests.
- **Hosted applications:** Gemini and Groq are the intended hosted providers behind configurable primary/fallback routing. Choose routing by task quality, privacy, quota, latency and cost; do not assume unlimited free usage.
- **Camber:** Retain as a development tool, not an application inference provider. The Camber Student offer shown by the user describes a cloud coding agent for data/scientific work, PostgreSQL/Trino/S3 connectivity, code execution and cloud compute. Evaluate it for coding assistance, debugging, PostgreSQL/crawler-result analysis, extraction experiments and long-running development jobs. Do not add it as a runtime dependency or send production user data without security/privacy review.
- **Student benefits:** The user reports free Camber Student and Gemini student access. This is not proof of unlimited Gemini Developer API quota or free production inference. Verify the relevant API tier/model, rate limits and data-use terms.
- **Role boundary:** Camber supports development work; Ollama runs local models; Gemini and Groq provide hosted inference. These roles are distinct.

This tooling/runtime clarification does not assert that any AI workflow or provider integration is implemented or production-ready.

## Decision record — immediate special milestone for AI and extraction operations (2 December 2026)

The user directed that shared AI architecture and extraction run controls be treated as a dedicated special milestone and implemented immediately, rather than being placed at the end of the numbered roadmap. See `milestones/SPECIAL-AI-RUN-OPERATIONS.md` for scope and acceptance criteria. This milestone takes priority over unrelated planned work on `dev`. It does not activate automated scheduling or authorize paid infrastructure.

Key decisions: all Scout AI features use one provider-independent application boundary with replaceable Ollama, Gemini and Groq adapters; deterministic workflows remain functional when AI is disabled or unavailable. Manual extraction gains durable start/pause/resume/cancel controls, progressive batch persistence, source/run progress and bounded graceful shutdown. The Operations UI owns detailed controls; other pages retain their existing data during a run and show only a compact activity indicator, refreshing affected data after completion. Paused, cancelled, partial or failed runs must not reconcile or expire vacancies. Existing data, adapter contracts, freshness rules, security and Scout/Thungatha separation remain protected.

## Decision record — expanded AI coverage and repository structure — 2 December 2026

The immediate special milestone `SPECIAL-AI-RUN-OPERATIONS` is expanded to include two additional foundations:

- Maintain an evidence-based inventory of all Scout AI usage, not only vacancy enrichment. Explicitly include local/Cape Town employer discovery and evidence gathering, careers-page and ATS discovery, employer/source classification assistance, vacancy extraction/description structuring/classification/normalisation, and employer-logo candidate assessment/verification. Clearly distinguish working integrations from experimental code, dormant scaffolding, manual research and future plans.
- AI may assist local employer discovery by surfacing candidates and evidence, but must not invent employer identity, local recruitment history, official source relationships or geographic relevance. Existing geography and evidence rules remain authoritative. AI cannot approve sources, bypass gates or publish.
- Define a clear target repository folder/file structure with ownership rules and a migration map. Reorganise the existing backend, frontend, tests, registries, migrations, diagnostics, scripts and documentation in small verified batches. Preserve historical reports and useful investigations; update all imports, configuration, test discovery and CI references.
- This work remains part of the immediate special milestone and does not activate scheduling or approve paid infrastructure. See `milestones/SPECIAL-AI-RUN-OPERATIONS.md` for scope and acceptance criteria.

## Operating-model decision — remove employer/source approval entirely (3 December 2026)

The administrator adds only companies they have already researched and chosen to include. Company registration is therefore the sole inclusion decision. Every registered company and every registered recruitment source is immediately included in extraction batches. Remove employer approval, source verification, source permission, activation and all eligibility checks based on those concepts from code, database schema, API contracts, frontend, tests and current documentation. Company management has no approve/reject/archive/deactivate action; the only company-management action is deletion. Source operational health and extraction outcomes may still be recorded for diagnostics, but must never gate batch inclusion. Historical migrations remain immutable; do not restore removed approval columns.

## Decision record — incremental post-extraction cleaning and age classification (4 December 2026)

- The 35-day recurring-extraction rule is an admission rule for incoming vacancies. It prevents stale records returned by a source from being newly inserted; it does not clean up or delete records already stored in Scout.
- Post-extraction evaluates the stored vacancy population, including vacancies created before the latest extraction and records not returned by that extraction. The initial post-extraction rollout performs a deterministic backfill over existing stored vacancies.
- The post-extraction **Expired** cleanup category means the effective employer/source activity date is older than 35 days. It is a review/cleanup classification, not proof that the vacancy has closed and not, by itself, a lifecycle transition to `expired`, publication suppression or deletion. Actual lifecycle expiry/removal remains governed by the existing complete-inventory evidence rule; failed or partial extraction cannot expire vacancies.
- Freshness evaluates `published_at` first; only when it is older than 35 days does a valid `source_updated_at` qualify as a recent update. If publication date is missing, use a valid update date; if both are unknown, preserve unknown-date handling. Scout observation timestamps must never be substituted.
- AI cleaning is incremental and idempotent. A new eligible vacancy is cleaned once; an existing vacancy is sent to AI again only when its relevant normalized content fingerprint changes, the cleaning prompt/schema version changes, or an operator explicitly requests a retry/reprocess. Extraction frequency, batch ID and observation timestamps alone must not trigger AI calls.
- Routine extraction must not cause a full-database AI pass. Deterministic classification may sweep existing records, but AI selection is limited to eligible records without a successful cleaning result for the current content fingerprint and prompt/schema version. Failed cleaning retries only the affected vacancy, not the entire batch.

## Decision record — strict South African vacancy-location eligibility (5 December 2026)

This decision supersedes earlier geographic rules that accepted broad country/province evidence, described Cape Town-only vacancy relevance, or treated a South Africa mention as sufficient. Thungatha Scout's vacancy-ingestion eligibility is based on the vacancy's own verifiable work location.

- A recognised South African populated place is sufficient. Employers may provide only a town/city name; they are not required to include a province or country.
- `South Africa`, `ZA`, `ZAF`, a province name, or any combination that does not identify a recognised populated place is insufficient on its own.
- All explicit remote vacancies are excluded, including remote roles tied to a South African city and vacancies listing both office and remote options. Employer location and country references do not establish the vacancy's work location.
- Verified non-South-African locations are excluded. Missing, unknown or ambiguous location evidence is not admitted; it remains unresolved for review/diagnostics rather than being guessed.
- Never infer vacancy location from employer headquarters, employer address, company country, or unrelated job-description text.
- Resolve each location independently for multi-location vacancies. Preserve every original location and its resolution evidence. A verified South African place may qualify a multi-location vacancy, but international locations must remain explicitly represented.
- Apply one deterministic backend geographic eligibility policy across all vacancy-ingestion paths before persistence. Search/export filters cannot compensate for vacancies that should not have entered Scout.

### Geographic reference data decision

Use the GeoNames South Africa country-specific extract (`ZA.zip`) as the initial local reference dataset. Do not download the worldwide GeoNames dump. Filter offline to relevant populated-place records (feature class `P`) and the alternative names needed for matching; exclude unrelated geographic features. Inspect actual coverage, collisions, source version and attribution requirements before import. Store only the compact processed reference data in Scout's existing PostgreSQL database, record its source/version/import date, and measure its storage footprint against the 500 MB Supabase allowance. Do not add a live geocoding API or per-vacancy external lookup. Do not assume GeoNames fully covers suburbs or municipality relationships; supplement only where measured gaps justify it.

Exact normalized names and verified aliases may establish a match. Fuzzy matching may suggest candidates but cannot independently approve ambiguous locations. Country/province-only, all remote, missing and ambiguous values must not be treated as South African populated places.

The existing vacancy population must not be bulk-deleted or rewritten under this decision without a separately reviewed impact report and explicit approval. This is a geographic eligibility rule, not permission for destructive cleanup.

Implementation is tracked in `milestones/SPECIAL-RECURRING-EXTRACTION.md`, checkpoint REC-09. This decision does not change company/source registration or source-discovery behavior.

## Decision record — recurring extraction and post-extraction workflow boundaries (8 December 2026)

This decision aligns the existing recurring-extraction and post-extraction-cleaning milestones. It does not change employer onboarding or the existing onboarding/initial-extraction workflow.

- **Onboarding and initial extraction:** existing workflow; explicitly outside the scope of the recurring-extraction and post-extraction milestones. Do not restructure, replace or route it through recurring extraction as part of this work.
- **Recurring extraction:** currently initiated manually. It uses already registered source configuration, retrieves vacancies, applies the shared freshness and geographic admission rules, and inserts eligible new source/job identities. It skips existing identities and does not update them, run AI cleaning, classify the stored population, delete records or publish directly.
- **Post-extraction:** a separate Scout-database workflow. It classifies the stored vacancy population, including a one-time deterministic backfill of existing records, then incrementally processes new, unclassified or otherwise eligible work. It does not infer that a vacancy disappeared because it was absent from an extraction response.
- **Geography:** the strict 5 December 2026 recognised-South-African-populated-place rule applies before persistence to all new ingestion paths. Post-extraction geographic classification is needed for legacy/already-stored records and must use the same rule; it must not define a looser South African scope.
- **Freshness:** the conditional publication-date/update-date precedence and inclusive 35-day boundary are shared. Recurring extraction uses the result as an admission decision for incoming records. Post-extraction uses it to classify the stored population. Unknown dates may retain the existing recurring admission behavior, but post-extraction classifies them as Unknown date and excludes them from AI.
- **AI cleaning:** mandatory for every eligible vacancy requiring cleaning, subject only to the successful fingerprint plus prompt/schema-version cache. This dedicated rule does not make all other AI-assisted extraction/classification tasks mandatory.
- **Evidence:** retain the original normalized source description and provenance separately from AI-cleaned output. Full raw HTML is not retained by default. AI-cleaned text is derived content, not source evidence and not an independent publication approval.
- **Failure isolation:** extraction and cleaning have separate outcomes. A cleaning failure cannot retroactively fail, undo or delete successfully persisted extraction data.
- **Scheduling:** after hosting and explicit scheduler acceptance, the scheduler will start the same recurring-extraction workflow as the manual trigger at 06:00 and 18:00 Africa/Johannesburg, 12 hours apart. The maximum run duration is one hour. This decision does not activate the scheduler or settle the post-extraction trigger mechanism.
- **Unresolved before implementation:** define whether successful AI cleaning is a hard prerequisite for publication or whether a vacancy may publish using its original description when cleaning fails. Also define the retention period for minimal deleted-identity tombstones. Do not infer either policy from the cleaning or extraction milestones.

## Decision record — phased geographic reference rollout (10 December 2026)

This decision clarifies the rollout sequence for the existing South African populated-place eligibility policy; it does not narrow the intended national coverage.

- The first geographic reference-data rollout covers **Gauteng and Western Cape** only. These are the initial provinces to validate end-to-end location resolution and vacancy persistence.
- Add further South African provinces incrementally after the initial two-province coverage is working reliably. The data model, importer and resolution logic must remain province-agnostic so expansion does not require redesign.
- Every location included in the supplied reference dataset is accepted as reference data. There is no manual approval, pending status or classification-review workflow for these records.
- Geographic reference CSVs contain only the reference fields required for import: `geoname_id`, `name`, `province_name`, `province_code`, `feature_code`, `latitude`, `longitude` and `population`. Do not add `category`, `review_status` or `review_notes`.
- This phased rollout supersedes the assumption that the complete national GeoNames dataset must be imported before the first geographic validation. The national South African coverage remains the target; province expansion is staged.


## Decision record — exclude all remote vacancies (10 December 2026)

The user reversed the earlier allowance for remote roles tied to a South African city. Thungatha Scout now excludes remote vacancies completely to avoid admitting ambiguous or broad remote listings.

- Any explicit remote designation excludes the entire vacancy, including `Remote - Cape Town`, `Remote - South Africa`, `Remote - Worldwide`, and remote/hybrid combinations.
- A listing that includes both a recognised South African office location and an explicit remote option is excluded. A resolved city must never override a remote component.
- The shared resolver must give any remote component precedence over resolved, ambiguous, country or province evidence.
- This is an ingestion eligibility rule applied before persistence across all ingestion paths. It does not authorise deletion or mutation of existing vacancy rows.
- The previous 10 December allowance for remote roles anchored to a recognised South African place is superseded.
