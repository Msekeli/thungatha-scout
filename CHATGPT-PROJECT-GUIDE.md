# ChatGPT Project Guide — Thungatha Scout

Use this document as the operating brief for ChatGPT conversations and implementation tasks in this repository. It is a concise project context, not a replacement for source code, milestone evidence or coding standards.

## Product objective

Build Thungatha Scout as an unattended employer-sourced vacancy ingestion and publishing system. The administrator manually adds companies they have already researched and chosen to include. Adding a company is the complete inclusion decision; registered sources are immediately included in extraction. Scout should then run without routine vacancy-by-vacancy approval.

V1 vacancy scope: South Africa-wide under the recognised-populated-place rule; Greenhouse reference adapter; existing Lever and Teamtailor work preserved; next adapter sequence is Workable then Workday, followed by employer-specific SuccessFactors investigation; private admin UI; automated extraction, validation, deduplication, exception handling and publishing. Greenhouse is the reference flow already exercised through Thungatha publication. No public job-search frontend and no recruiter self-service.

## Current decisions — do not silently change

- Frontend: React + TypeScript + Vite + Tailwind CSS v3; Vercel is the selected first frontend host.
- Backend: FastAPI (Python) HTTP API plus separately executable scheduled/background processing. Heroku is the selected initial backend host; keep core application services provider-portable.
- Frontend styling: Tailwind CSS v3 for layout and responsive structure; global CSS design tokens and semantic component classes in `frontend/src/styles/` own colours, surfaces, borders, shadows and status treatments. Avoid hardcoded visual palette utilities inside components.
- Admin authentication: Supabase Auth, restricted to the one configured administrator email. Public sign-up/registration is disabled. Backend independently validates JWTs and checks the email allowlist for every protected operation; store the allowlisted email server-side. Browser uses only the Supabase URL and publishable/anon key.
- Initial hosting: Vercel for the frontend and Heroku for the FastAPI backend. The first deployed workflow remains manually operated; automated scheduling is deferred until after hosting and explicit scheduler acceptance. Do not provision additional paid resources or change hosting without cost review and approval.
- Scout operational database: a dedicated Supabase PostgreSQL project.
- Thungatha destination: the existing Thungatha Supabase PostgreSQL project.
- Do not use MongoDB or Azure Table Storage in the current v1 architecture.
- Do not put Scout's raw operational, rejected, unresolved or exception/history records in Thungatha. Publish only the validated public-facing projection that passes deterministic gates. Whether successful AI cleaning is a hard publication prerequisite remains unresolved and must be decided before implementation.
- Follow the active ATS sequence in the source of truth and `IMPLEMENTATION-PLAN.md`: Workable first, Workday second, then investigate SuccessFactors employer by employer. Existing Greenhouse, Lever and Teamtailor work must be preserved. Do not silently add providers beyond the approved registry.
- `placement_partner` is a separate recruitment/staffing pipeline, not a direct-employer ATS adapter.
- The Azure for Students credit is exhausted. Never assume Azure hosting/storage is free. Do not upgrade subscriptions or provision paid Azure resources without explicit user approval and a cost estimate.
- Supabase Free is suitable only for development/low-volume evaluation until inactivity pausing, backups, capacity and production reliability are addressed.
- First deployment uses administrator-triggered manual extraction; automated scheduling is deferred until after hosting. Preserve the future target schedule of 06:00 and 18:00 `Africa/Johannesburg`, maximum one hour per run, with overlap prevention and per-source progress. Do not claim scheduling is active.
- Work on branch `dev` only unless the user explicitly instructs otherwise.

## Product workflow

1. Admin manually adds a company and supplies its official careers/ATS URL.
2. Backend detects a configured registry adapter, inspects source metadata and returns a preview.
3. The company and source are immediately included in extraction.
4. The existing manual trigger runs recurring extraction against registered sources; automated scheduling is deferred until after hosting and acceptance.
5. Recurring extraction applies source-scoped identity, freshness and the strict South African populated-place gate, then inserts eligible new vacancies only. It does not update existing vacancies or perform AI cleaning.
6. A separate post-extraction workflow classifies the stored Scout population, performs an initial deterministic backfill and then works incrementally.
7. Every eligible vacancy requiring cleaning receives mandatory AI cleaning, unless a successful result exists for the same relevant content fingerprint and prompt/schema version. Original normalized source text remains separate from cleaned output.
8. Deterministic publication gates remain authoritative. AI cannot approve or publish; whether successful cleaning is a hard publication prerequisite remains unresolved.
9. Extraction and cleaning outcomes are independent. Cleanup-queue records remain in Scout for operator review; classification does not automatically delete them.

An official ATS is provenance, not a guarantee of vacancy quality. A vacancy must have a meaningful title/description, employer identity, a recognised South African populated-place work location, usable application destination, stable identity, valid content and no unresolved high-confidence duplicate. Explicit remote vacancies, country-only/province-only labels, verified international locations and missing/ambiguous locations are not eligible. Failed/partial extraction never expires jobs.

General AI-assisted extraction and classification remain selective for difficult or ambiguous cases. The dedicated post-extraction cleaning workflow is different: AI cleaning is mandatory for every eligible vacancy that requires cleaning, subject to the successful fingerprint and prompt/schema-version cache. Deterministic code owns identity, URLs, geographic eligibility, freshness, deduplication, state transitions and publishing. AI cannot invent evidence or bypass deterministic gates. Record the reason/evidence/rule version for every automated decision.

## Data boundary

Scout Supabase stores employers, sources, vacancy observations/versions, extraction runs, quality outcomes, exceptions, audit events and publishing ledger. Thungatha Supabase stores only the public-facing employer/vacancy projection required by the main application. Keep separate credentials and schemas/projects. Backend only for privileged writes; never expose service-role keys in browser code.

Avoid retaining full HTML snapshots by default. Use bounded retention for any raw evidence. Do not create a new version for unchanged content. Preserve useful audit history and archive rather than cascade-delete.

## Working method

- Read `AGENTS.md`, source of truth, implementation plan, active milestone, technical approach and coding standards before implementation.
- Inspect the live `dev` tree and relevant code/tests; do not assume prior summaries describe current files.
- Before implementing conditional rules, write out the decision sequence and test it against concrete examples, including missing fields and boundary cases. Check that the result makes sense for the stated product goal; do not convert conditional wording into unconditional field precedence. If documentation conflicts or the outcome is surprising, stop and ask rather than guessing.
- State the current milestone/checkpoint and intended outcome.
- Make small, focused changes. Do not restart architecture planning unless implementation evidence reveals a real issue.
- Preserve historical experiments and reports. Do not claim absent historical code is present.
- Add tests for changed behavior and report exact commands/results. If tests are not run, say so.
- Do not provision paid services, change subscriptions, deploy production or delete data without explicit approval.
- Update source of truth, implementation plan and milestone records when a product decision changes.
- Never mark a milestone Accepted without evidence and explicit user acceptance.
- Report branch, changed files, commit, verification and remaining gaps.

## Immediate implementation direction

1. Confirm the separate Scout Supabase project and inspect Thungatha's existing publishing schema.
2. Define Scout's PostgreSQL schema and explicit Thungatha publishing contract.
3. Implement the Python backend foundation and persistence.
4. Keep Greenhouse as the proven reference adapter. Implement Workable, then Workday, through the shared adapter contract. Investigate SuccessFactors with Crawlee per employer; generalise only if a common public retrieval pattern is proven.
5. Build the React admin against the backend API.
6. Implement deterministic quality gates and exception review.
7. Verify the existing manual extraction workflow, complete security hardening and single-admin authentication, then deploy the frontend to Vercel and backend to Heroku. Defer automated scheduling and remaining product capabilities until after first hosting.

The user prefers concise, direct guidance, maintainable code, low operating cost and no unnecessary abstractions. Do not ask the user to repeat decisions already recorded here.

## South African careers crawler and AI direction — 12 November 2026

Use **Crawlee for Python** for bounded employer careers-page discovery, platform fingerprinting and generic public-page extraction. This supersedes the 11 November Scrapy proposal. Start with HTTP crawling; use Crawlee's Playwright integration only when evidence proves browser execution is necessary. Known ATS sources route to their existing adapters; never scrape the same board twice. No second database, direct Thungatha writes, or access-control bypasses.

Gemini and Groq are replaceable AI providers behind one small interface. Deterministic extraction/classification runs first. For the dedicated post-extraction cleaning workflow, AI cleaning is required only for eligible new/changed vacancy content that has no successful result for the current content fingerprint and prompt/schema version; routine extractions must not trigger a full-database AI pass. Other AI-assisted extraction/classification remains selective for difficult cases. Configure primary/fallback rather than calling both on every record. Cache by content hash and prompt/schema version; bound input, tokens, latency and retries; validate structured responses. AI cannot invent evidence, approve sources, override quality gates or publish. AI and crawler remain disabled until local configuration and smoke tests are complete.

Backend optional groups: `crawler` (Crawlee + Playwright integration), `ai` (Google GenAI + Groq SDK), and `dev`. From `backend/`, install with `python -m pip install -e ".[dev,crawler,ai]"`. Configure credentials only in ignored `.env`; never commit secrets. See `docs/CAREER-PAGE-CRAWLER-IMPLEMENTATION.md` and `milestones/M4-SA-CAREERS-CRAWLER.md` for the architecture and execution plan. Heroku is the selected initial FastAPI backend host, deployed with the Python build path; Vercel hosts the frontend. Automated scheduling and Zyte hosting are deferred. Keep Crawlee provider-neutral. Docker is a later packaging milestone, not a first-deployment requirement. Verify current student-credit eligibility and cost before provisioning; do not incur unapproved paid usage.

## First-class AI strategy across Thungatha and Scout — 20 November 2026

AI is a product capability to implement in both applications, not a marketing label. This is the target direction; do not claim that any feature is available until its end-to-end implementation and tests are verified.

| Technology    | Role                                                    | Thungatha                                                        | Thungatha Scout                                                                                                      |
| ------------- | ------------------------------------------------------- | ---------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| Google Gemini | Primary hosted AI provider                              | CV-to-vacancy fit analysis, CV improvement and career assistance | Difficult careers-page extraction, job-description structuring, vacancy classification and ambiguous-data resolution |
| Groq          | Alternative hosted provider / optional fallback         | Alternative for supported AI features                            | Alternative for extraction, classification and normalization                                                         |
| Ollama        | Default local model runtime for development and testing | Main local test path for Thungatha AI workflows                  | Main local test path for extraction prompts, structured JSON and classification                                      |
| Qwen 3.5 4B   | Initial local model candidate through Ollama            | Test Thungatha AI integration locally                            | Test Scout extraction and normalization locally                                                                      |
| Camber        | Cloud coding agent and data/scientific-work workload    | Development assistance; not an application inference dependency  | Development assistance, PostgreSQL/crawl-result analysis, extraction experiments and long-running jobs               |

### Architecture rules

- Ollama is the default local inference runtime during development and testing; Qwen 3.5 4B is the initial model candidate. Use it for most local prompt, extraction and structured-output testing.
- Gemini and Groq are hosted provider implementations behind one replaceable interface. Use them occasionally during development for comparison; once hosted, they are the intended application providers with configurable primary/fallback routing.
- Camber is a cloud coding agent for development assistance and data/scientific work, including PostgreSQL analysis and long-running jobs. It is not an inference provider or application runtime dependency. Review access and data handling before connecting project data.
- Scout runs deterministic extraction first and invokes AI for difficult or ambiguous content. AI output is schema-validated and evidence-backed before entering the existing quality pipeline.
- Thungatha exposes user-facing job-fit analysis, CV improvement and career assistance grounded in the user's actual profile and vacancy. AI must not invent qualifications or work history.
- Deterministic code owns identity, URLs, deduplication, lifecycle, hard quality gates, authorization, persistence and publishing. AI cannot approve sources, override gates or publish.
- Cache by content hash plus prompt/schema version; bound tokens, inputs, timeouts, concurrency and retries. Keep provider keys server-side and minimize personal data sent to hosted providers.
- Provider outage, invalid output or disabled AI must not corrupt data or break deterministic workflows.

### Current implementation truth

Scout's optional dependency list and environment template contain Gemini/Groq scaffolding, but `AI_ENABLED=false` and model identifiers/API keys are unset in the example configuration. This is not a working AI integration. Ollama/Qwen workflows and any Camber-assisted development workflow also require validation. Track each feature as planned, implemented, locally tested, provider-tested or accepted with evidence. Do not describe the applications as AI-powered based only on SDK dependencies or configuration placeholders.

See the dated AI strategy decision in `THUNGATHA-SCOUT-SOURCE-OF-TRUTH.md` and the runtime design in `TECHNICAL-APPROACH.md`.

## Immediate priority override — 2 December 2026

The next implementation priority on `dev` is the dedicated special milestone `SPECIAL-AI-RUN-OPERATIONS`, documented in `milestones/SPECIAL-AI-RUN-OPERATIONS.md`. Implement it immediately before unrelated roadmap work. It establishes shared provider-independent AI infrastructure and reliable manual extraction run controls, progressive persistence, graceful shutdown and a lightweight Operations UI. Do not activate automated scheduling as part of this milestone. Preserve existing page data while runs are active; show a compact global activity indicator and refresh affected views after terminal completion. The detailed milestone document is authoritative for scope and acceptance.

## Special milestone scope update — 2 December 2026

For `SPECIAL-AI-RUN-OPERATIONS`, do not limit the AI audit to vacancy enrichment. Map every current, experimental, scaffolded and planned AI use, including local employer discovery, careers-page/ATS discovery, employer/source classification assistance, vacancy extraction and normalisation, and logo candidate assessment/verification. Record actual invocation status and deterministic fallback. Also define a reviewed target repository structure and staged file-move map before reorganising code; preserve useful diagnostics and historical evidence.
\n\n## Company inclusion rule — 3 December 2026\n\nOnly companies deliberately added by the administrator are registered. Adding a company is the sole inclusion decision. There are no employer approval, source verification, permission or activation states, UI controls, API endpoints or batch eligibility checks. Every registered source is included in extraction batches automatically. The only company-management action is deletion. Operational source health and extraction outcomes remain diagnostic and never gate inclusion.\n

## Vacancy location eligibility — decision dated 5 December 2026

Scout admits a vacancy only when its own work-location evidence resolves reliably to a recognised South African populated place. A town/city name alone is sufficient; the employer need not supply province or country. Country-only (`South Africa`, `ZA`, `ZAF`) and province-only labels are insufficient. Explicit remote vacancies, verified international locations, and missing/unknown/ambiguous locations are not admitted. Never infer vacancy location from employer headquarters or unrelated description text.

Use the GeoNames South Africa-only `ZA.zip` extract as the initial offline reference. Filter to relevant populated-place records and necessary alternative names, measure the compact import's actual database footprint, and avoid the worldwide dump or per-vacancy external geocoding calls. Exact names and verified aliases can resolve automatically; fuzzy matches may suggest candidates but cannot approve ambiguous locations. Preserve raw location and resolution evidence. A shared backend eligibility gate must run before persistence across all ingestion paths. See REC-09 in the special recurring-extraction milestone and the dated decision in the source of truth.


## Location search proximity policy (decision: 8 December 2026)

- Vacancy eligibility and location search are separate concerns. The South African populated-place gate determines whether a vacancy may be ingested; proximity search only determines which already-eligible vacancies are returned for a location query.
- A location search uses the selected recognised place as its centre and a configurable proximity radius. The agreed default radius is **100 kilometres**.
- The 100 km radius is a search default, not a hardcoded eligibility rule. Keep it configurable so the product can change the default or allow a narrower/wider selection without changing ingestion rules.
- Include vacancies whose resolved place coordinates fall within the selected centre's radius. Do not include a separate place merely because it is commonly associated with the same metro or region.
- Preserve and display each vacancy's actual resolved place. A vacancy in Stellenbosch or Durbanville must not be relabelled as Cape Town; where included by distance, it remains identified by its own location.
- Use the locally stored geographic coordinates from the South African reference data. Do not add per-search or per-vacancy calls to the GeoNames service.
- This search policy does not relax the location eligibility rules, infer missing locations, or change the shared pre-persistence gate.
