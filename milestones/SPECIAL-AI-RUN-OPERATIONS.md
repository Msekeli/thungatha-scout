# Special Milestone — Shared AI Foundation and Run Operations

**Identifier:** SPECIAL-AI-RUN-OPERATIONS  
**Priority:** Immediate — next implementation priority on `dev`  
**Status:** In review — implementation and automated quality gates complete; explicit user acceptance pending  
**Decision date:** 2 December 2026  
**Scope:** AI capability mapping and shared architecture, employer/local discovery, reliable extraction run operations, and repository structure

## Purpose

Establish a documented view of every current and intended AI use across Scout, one consistent AI integration boundary, a maintainable repository structure, and extraction runs that are observable and controllable. This is a focused special milestone, not a new phase at the end of the roadmap. Work begins immediately and takes priority over the previously planned next adapter or unrelated roadmap tasks. Existing milestones remain in place; this milestone coordinates only the overlapping work required for these foundations.

## Product decisions

1. AI-consuming features use one provider-independent application interface and shared request/response contracts. Feature-specific capabilities remain separate services; do not build one oversized abstract class.
2. Provider implementations are replaceable. Ollama is the default local development/test runtime; Gemini and Groq are configurable hosted providers. Provider selection, primary/fallback policy and model settings are configuration, not feature-level hardcoding.
3. Shared AI infrastructure owns provider routing, bounded timeouts/retries/concurrency, structured-output handling, schema validation, safe error reporting, usage metadata and caching keyed by input/content plus prompt and schema versions.
4. AI is optional assistance. Deterministic extraction and business rules remain authoritative. AI outages, disabled configuration or invalid responses must not break deterministic retrieval, persistence or lifecycle processing. AI cannot invent evidence, approve sources, bypass quality gates or publish.
5. Manual extraction remains the active trigger mode. Do not enable a scheduler as part of this milestone. Design the run coordinator so a future scheduled trigger can reuse it without a second execution pipeline.
6. The Operations UI owns detailed run controls and progress. Other pages retain their current data and state during a run. They may show a small non-disruptive run indicator, but should not clear, reload or progressively mutate their existing views. Refresh affected data after terminal completion.
7. Do not add a new page solely for run controls. Extend the existing Operations experience.
8. No new paid service, hosting commitment or recurring workload is approved by this milestone.

## Workstreams and checkpoints

### A — Shared AI foundation

- Inspect all current AI-related code, dependencies, settings, tests and call sites before designing the interface.
- Define provider-neutral contracts for generation and structured task output, including model/provider metadata, usage, timeouts and typed failures.
- Implement provider adapters for the providers already approved and present in the project strategy: Ollama, Gemini and Groq. Do not claim a provider works until its integration is tested.
- Centralise configuration, provider selection, optional primary/fallback routing, bounded retries/timeouts/concurrency, caching and observability.
- Keep feature-specific prompts, schemas and validation in capability services (for example vacancy description enrichment or classification), not in provider adapters.
- Migrate existing Scout AI call sites to the shared capability boundary. Remove duplicated provider-specific handling only after equivalent behavior is covered.
- Test disabled AI, provider outage, timeout, malformed/invalid structured output, fallback, cache hit/miss and deterministic continuation.

### B — Run lifecycle and execution control

- Model durable run states and valid transitions, including queued, running, pause-requested, paused, cancel-requested, cancelled, succeeded, partial and failed as justified by the existing persistence model.
- Provide explicit start, pause, resume and cancel operations with authorization and idempotent requests.
- Pause at safe checkpoints: stop scheduling new source/batch work, allow or cancel in-flight operations according to a bounded policy, persist progress, and resume without duplicating committed work.
- Cancellation is distinct from pause. Preserve committed valid batches; do not start further work; finish with an explicit cancelled outcome.
- Add bounded graceful shutdown for Ctrl+C/process termination. Stop accepting new work, signal active runs, await/cancel in-flight tasks within configured bounds, persist terminal/interrupted state and release resources. Do not leave runs silently stuck as running.
- Prevent overlapping runs unless explicitly supported by a documented concurrency policy. Keep source-level and run-level outcomes distinguishable.
- A process crash must be recoverable: detect abandoned running states and mark/requeue only according to an explicit, tested recovery policy. Never silently resume unsafe work.

### C — Progressive extraction and persistence

- Use controlled global and per-adapter concurrency; do not launch every source simultaneously.
- Persist validated vacancy batches transactionally while a run is active so committed results are durable. Keep the run active and update progress as work advances.
- Record source-level state, stage, counts, timestamps, completeness and sanitised errors. Do not invent totals where they are unknown.
- Keep adapters provider-agnostic and preserve the common adapter contract where possible. Introduce streaming/batch callbacks only with a reviewed design and tests across supported adapters.
- Separate retrieval/persistence from optional AI enrichment so AI latency or failure cannot hold valid vacancies out of persistence.
- Reconcile missing vacancies and perform lifecycle expiry only after a sufficiently complete successful source inventory. Pause, cancel, partial failure and process interruption must never expire vacancies.
- Preserve freshness rules: vacancies missing required publication/update dates or older than the configured 35-day window remain ineligible.

### D — Lightweight Operations UI

- Show whether a run is queued, active, pausing, paused, cancelling, cancelled, completed, partial or failed.
- Show current source/stage, progress counts when known, elapsed time and actionable error summaries.
- Provide Start, Pause, Resume and Cancel controls according to valid backend state transitions.
- Disable invalid actions and clearly indicate when a request is pending.
- Display a compact global run indicator on other pages without replacing their data or forcing repeated reloads.
- Refresh Companies, Jobs and relevant metrics once a run reaches a terminal state. Preserve the currently displayed content while it is active.
- Avoid WebSockets or new infrastructure unless polling is shown to be inadequate. Prefer lightweight status polling with bounded frequency and cleanup.

### E — AI usage inventory and workflow integration

- Produce an evidence-based inventory of every current, experimental, scaffolded and planned AI use in Scout. For each use, record its workflow, code entry point, current status, provider/model, inputs, outputs, evidence requirements, deterministic owner, failure behavior, tests and whether it is enabled.
- Explicitly cover employer discovery and local employer discovery (including Cape Town candidate research and evidence gathering), careers-page discovery, ATS/platform identification, employer/source classification and verification assistance, vacancy extraction, description structuring, vacancy classification/normalisation, and employer-logo candidate assessment/verification.
- Inspect existing AI-related implementations rather than assuming the only call site is vacancy enrichment. In particular, audit the existing vacancy AI pipeline/provider/enrichment modules and the employer-branding logo AI clients and verification modules.
- Distinguish AI that is actually invoked from SDK/dependency scaffolding, dormant code, manual research workflows and future proposals. Do not label a workflow AI-powered without verified end-to-end evidence.
- Identify duplicated provider-specific logic and map each capability to the shared AI boundary. Keep capability-specific prompts, schemas, evidence rules and outputs owned by their domain services.
- For local employer discovery, AI may help find candidate employers, careers entry points and supporting evidence, but must not fabricate local presence or recruitment history. Employer identity, official source relationship, geographic relevance and approval remain evidence-based decisions; headquarters/address must not be substituted for vacancy-location evidence.
- Define which AI uses are appropriate, optional, deferred or prohibited. AI must not approve employers/sources, grant source permission, invent evidence, bypass deterministic gates, write directly to the Thungatha destination or publish.
- Include provider-offline, disabled-AI and invalid-output behavior for each capability so deterministic workflows continue safely.

### F — Repository structure and controlled reorganisation

- Audit the complete current repository tree, including backend packages, frontend feature folders, tests, registries, migrations, diagnostics, scripts, reports, documentation and configuration. Identify misplaced files, duplicate responsibilities, oversized modules, vague folder ownership and inconsistent naming.
- Produce and review a target folder/file structure before moving code. The target must show the responsibility and ownership of each major directory and the intended location for new features, tests, AI capabilities/providers, discovery workflows, extraction orchestration, persistence, registries, operational diagnostics and documentation.
- Keep the structure aligned with the existing architecture and deployment model. Prefer clear domain/feature ownership and explicit application/infrastructure boundaries; do not create layers or folders that have no concrete responsibility.
- Establish a clear distinction between production application code, automated tests, live/opt-in integration tests, one-off diagnostics/research tools, operational scripts, registries/configuration, migrations, and historical reports.
- Define naming and file-size rules consistently with AGENTS.md and CODING-STANDARDS.md. Every handwritten source file remains at or below 100 physical lines; split by cohesive responsibility, not arbitrary fragments.
- Create a file-move map showing current path, proposed path, reason, and all affected imports/configuration/test discovery/CI/documentation references.
- Reorganise in small, verifiable batches. Preserve behavior and history; do not delete useful experiments, diagnostic evidence, registries or reports merely because they are not runtime code.
- Update package imports, test configuration, tooling, deployment configuration, CI workflows and documentation in the same relevant change. Run targeted tests plus mandatory naming and line-limit checks after each batch.
- Document the final tree and rules so future contributors and AI coding tools place new files consistently. Do not create speculative empty folders.

## Explicit non-goals

- Do not activate automatic scheduling in this milestone.
- Do not build a separate Operations page.
- Do not redesign unrelated Companies, Jobs, onboarding or review workflows.
- Do not introduce microservices, message brokers, paid queues or new hosted infrastructure without a demonstrated need and explicit approval.
- Do not delete employer/source records or historical extraction evidence.
- Do not change Thungatha publishing policy or bypass deterministic quality gates.
- Do not replace the existing crawler or ATS adapters wholesale.
- Do not apply a cosmetic, repository-wide file move without a reviewed target structure and dependency map.
- Do not add AI to every workflow by default; each use must have a justified role, evidence contract and deterministic fallback.

## Implementation order

1. Audit all current and planned AI usage, including local employer discovery, career/source discovery, logo assessment and vacancy enrichment; classify each use by verified implementation status.
2. Audit extraction/run lifecycle and the complete repository tree; produce the AI workflow map, current-vs-target folder structure, file-move map and persistence/schema impact.
3. Review the AI capability boundaries, provider-neutral contracts, run state/recovery model and target repository structure before broad implementation.
4. Implement and test shared AI contracts/providers, then migrate existing capability call sites without changing deterministic authority.
5. Implement durable run controls, bounded cancellation and graceful shutdown.
6. Add progressive batch persistence and source/run progress.
7. Reorganise the repository in small batches, updating all references and verifying each batch.
8. Integrate the lightweight Operations UI and non-disruptive global indicator.
9. Run regression checks across AI capabilities, local/employer discovery, all existing adapters and frontend workflows.

The workstreams may be split into small reviewable commits, but the milestone remains the immediate priority. Do not proceed with unrelated adapter expansion until the user reviews this milestone's implementation outcome.

## Acceptance criteria

- A complete AI usage inventory documents current, experimental, scaffolded and planned uses, including local employer discovery and employer-branding/logo verification.
- Every enabled Scout AI capability uses the same provider-independent infrastructure; no feature calls a provider SDK directly.
- Ollama, Gemini and Groq implementations have explicit configuration and tests; unconfigured/unavailable providers fail clearly without breaking deterministic workflows.
- Structured outputs are validated against task schemas and source evidence before use.
- Provider selection/fallback, retries, concurrency, timeout and caching are bounded and observable.
- A manually triggered run can be started, paused, resumed and cancelled through the existing Operations UI.
- Pause/resume preserves committed progress and does not duplicate persisted vacancies.
- Cancel preserves already committed valid results and prevents further work.
- Ctrl+C and process termination follow a bounded graceful-shutdown path; no run remains indefinitely marked running.
- Progress is visible at run and source level, including honest partial/failed outcomes.
- Validated vacancies become durable in batches during extraction.
- Other pages retain their current content during a run and show only a compact activity indication; affected data refreshes after completion.
- Partial, paused, cancelled or failed runs never perform missing-vacancy reconciliation or expiry.
- Existing freshness, identity, idempotency, security, source-permission and Scout/Thungatha data-boundary rules remain intact.
- The reviewed target repository structure, directory ownership rules and file-move map are documented; reorganised paths preserve imports, test discovery, configuration and CI behavior.
- Relevant backend/frontend tests, mandatory line-limit and naming checks, and adapter regression checks pass. Exact commands and results are recorded.
- No scheduler is activated and no unapproved paid resource is introduced.

## Progress record — 2 December 2026

### Initial AI-boundary audit and safety correction

- Confirmed the active vacancy-description path calls the shared runtime through `scout.vacancy_ingestion.vacancy_description_ai_provider`; the feature-specific prompt, Pydantic contract, preparation and HTML rendering remain in the vacancy domain.
- Confirmed the employer-logo assessment path calls the shared runtime through `logo_ai_clients.assess_logo_with_ai`; SVG rasterisation, image capability allowlisting, confidence threshold, cache identity and deterministic fail-open behavior remain in the branding domain.
- Confirmed Groq, Gemini and Ollama SDK/HTTP execution is isolated in `backend/scout/ai/provider_adapters/` in the inspected `dev` files. No direct provider SDK import was found in the inspected feature consumers.
- Identified a configuration defect: the provider registry could return configured providers while `AI_ENABLED=false`. The master switch now disables all providers regardless of `AI_ENABLED_PROVIDERS`; focused fixtures explicitly enable AI, and a regression test covers the disabled-master-switch case.
- Added `AI_ENABLED=false` to `backend/.env.example` to make the opt-in boundary explicit. This does not alter any local `.env` file.
- Updated files: `backend/scout/ai/provider_registry.py`, `backend/test-suites/unit-tests/test_ai_runtime.py`, `backend/test-suites/unit-tests/test_ai_runtime_validation.py`, `backend/test-suites/unit-tests/test_vacancy_ai_fallback.py`, `backend/test-suites/unit-tests/test_logo_ai_verification.py`, and `backend/.env.example`.
- File-limit review: the changed Python files inspected are at or below 100 physical lines; `test_ai_runtime.py` is exactly 100 lines and `ai_runtime.py` is 99 lines.
- Verification is pending: the backend test suite, Ruff, mandatory repository line-limit check and naming check have not been executed. A local checkout could not be refreshed in this environment, so no test result is claimed.
- This is an initial code-path audit, not the complete AI usage inventory or repository-structure review. Employer/local discovery, careers/ATS discovery, classification assistance, all planned workflows, and the complete recursive repository tree still need evidence-based inspection.

### Initial run-lifecycle audit

- The existing durable record is source-scoped: extraction_runs has one row per source attempt, with a running outcome and terminal success/empty/partial/failure outcomes. There is no parent run representing a manual all-sources operation.
- The existing API exposes per-source POST /sources/{source_id}/extract and GET extraction history. The existing Operations screen is IngestionOperationsPanel; it already provides the correct place to extend controls. No separate Operations page is needed.
- The frontend currently dispatches every configured source at once with Promise.allSettled in useVacancyFetching. This has no global or per-adapter concurrency limit, no pause/resume/cancel, and only a local React extracting boolean.
- Other pages do not currently receive a persistent global run indicator. Run progress is not polled while extraction is active.
- SourceExtractionService retrieves a complete adapter result, enriches it, and persists the vacancies in one batch transaction. CareerPageExtractionService persists crawl observations and then the resulting vacancy set; it does not expose progressive vacancy batches.
- ExtractionRunRepository.finish performs missing-vacancy reconciliation only when the source result is complete and successful. Partial and failed outcomes do not trigger expiry; preserve this invariant.
- The schema has no durable pause/cancel requests, parent run, source-stage progress or abandoned-run recovery policy. A process interruption can leave an extraction_runs row with outcome=running indefinitely.
- The existing career-page path catches crawl exceptions and records transient_failure. The ATS path wraps adapter retrieval failures in adapter_retrieval.py, but there is no general run coordinator or process-shutdown handler.
- No scheduler is active or proposed for this work. Manual operations remain the trigger.

### Initial architecture decisions to validate

- Keep extraction_runs as the source-level child record and add one parent manual-run record for the all-sources operation. The parent owns lifecycle state and aggregate progress; child records own source/adapter outcomes.
- Run sources through a bounded backend coordinator, not a frontend Promise.all fan-out. Pause/cancel requests are durable and observed at safe source/batch boundaries.
- Persist each validated source batch transactionally; only complete successful source inventories may reconcile missing vacancies.
- Use the existing Operations panel for detailed controls and a small shared shell indicator elsewhere. Preserve current page data while active and refresh affected views after terminal completion.
- Before implementing, define idempotent start/pause/resume/cancel semantics, stale-run recovery, shutdown behavior, source-level progress fields and migration compatibility in a focused design checkpoint.

### Audit artifacts and verification

- Added docs/AI-WORKFLOW-INVENTORY.md as an initial code-backed inventory and docs/EXTRACTION-RUN-OPERATIONS-DESIGN.md as a proposed parent/child run-control model. Both are review artifacts, not acceptance evidence. The AI inventory is explicitly incomplete until the full recursive repository tree and all research/diagnostic scripts are inspected.
- Changed the default local AI provider to Ollama (Qwen 3.5 4B in the example configuration); Gemini and Groq remain explicit hosted options. AI_ENABLED remains false by default; the user's actual .env is not changed.
- The AI master-switch regression fix and local-provider default changes have focused tests, but no tests, Ruff checks, line-limit script or naming script have been run in this environment.
- The full recursive repository tree is still unavailable through the current repository interface, and a local clone could not be refreshed. Do not create a purported complete file-move map or perform repository-wide moves until that audit is possible.

### Backend tree review — 2 December 2026

- Received and inspected the supplied 343-path tree. It represents the backend subtree, not the repository root: it contains .env.example, database-migrations, diagnostics, registry, scout, test-suites and the Zyte smoke-test project, with no frontend/, scripts/, docs/ or milestones/ paths.
- Reviewed all backend AI entry-point modules and the provider adapter boundary. In the inspected dev files, direct Groq and Google GenAI SDK imports are confined to provider_adapters/groq_adapter.py and provider_adapters/gemini_adapter.py; Ollama HTTP execution is confined to provider_adapters/ollama_adapter.py. logo_ai_clients.py and vacancy_description_provider.py call the shared runtime.
- Reviewed the six Workday diagnostic modules: they perform deterministic listing/detail retrieval, mapping and reporting; no AI invocation was identified.
- Logo discovery remains deterministic candidate discovery/validation, with optional AI assessment at logo_crawlee_candidate_validation.py. Logo refresh maintenance invokes the same discovery pipeline; it does not contain a separate provider client.
- The vacancy description sanitizer maintenance script is deterministic HTML sanitization and does not call AI.
- Confirmed database-migrations/0020-create-ai-enrichment-cache.sql exists. This confirms the migration file only; database application state is unknown.
- Confirmed AI_ENABLED defaults false in Settings and .env.example. Any existing local .env that omits AI_ENABLED will therefore keep AI disabled, even if provider keys/provider lists are configured. The user's local .env was not modified.
- Updated docs/AI-WORKFLOW-INVENTORY.md with backend-tree coverage, provider boundary and remaining repository-root audit.
- Remaining tree gap: obtain the repository-root tree to inspect frontend, scripts, docs, milestones, CI and other root-level assets before a complete repository reorganisation plan. Frontend run orchestration was separately inspected; no file moves or run-control schema/code have been made.

### Full repository audit and prompt-bound fix — 2 December 2026

- Retrieved the complete recursive Git tree for dev through GitHub's Git tree endpoint: 566 paths, truncated=false. This supersedes the earlier 343-path backend-only attachment.
- Confirmed root boundaries and existing domain layout. Added docs/REPOSITORY-STRUCTURE-REVIEW.md with the proposed target structure and a single staged move: relocate the vacancy-specific request wrapper from scout/ai/ to scout/vacancy_ingestion/. No move has been made; user review is required before the architecture change.
- Updated docs/AI-WORKFLOW-INVENTORY.md to record full-tree coverage. Current active AI invocations remain vacancy-description condensation and logo candidate assessment. Frontend discovery is API orchestration, not model inference. Planned employer/ATS discovery assistance and vacancy classification/normalization remain planned rather than implemented.
- Reviewed the current AI SDK boundary: Groq and Gemini SDK calls are in their provider adapters; Ollama HTTP calls are in its adapter. Feature consumers delegate through execute_ai_request.
- Found and fixed a real prompt-boundary defect in build_condensation_prompt: inserting the middle-omission marker could make the final prompt exceed AI_MAX_INPUT_CHARACTERS. The prompt builder now allocates the marker within the exact budget, and a regression test covers a 5,000-character description with a 1,000-character limit.
- Updated files for this fix: backend/scout/vacancy_ingestion/vacancy_description_preparation.py and backend/test-suites/unit-tests/test_vacancy_description_condensation.py. Both remain below the 100-line limit by direct physical-line inspection.
- Confirmed the architecture compliance workflow runs backend pytest, line-limit and naming checks, frontend branding tests, TypeScript typecheck and frontend build. These have not been run in this session. No CI result is claimed.
- Vercel has not been accessed or modified.

### Full-tree and regression follow-up — 2 December 2026

- The user's 343-path attachment is the backend subtree. Retrieved the actual recursive dev Git tree separately: 566 paths, truncated=false, including backend, frontend, root docs, milestones, scripts and GitHub workflows.
- Updated docs/AI-WORKFLOW-INVENTORY.md to close the stale backend-only audit wording. The current active AI call paths are vacancy-description condensation and logo candidate assessment. Frontend careers discovery calls deterministic API endpoints and contains no model invocation. Planned employer/ATS discovery assistance and vacancy classification/normalization remain planned.
- Corrected the inventory's original-description note: all five ATS mappers inspected preserve the original provider payload, and the generic JSON-LD mapper retains the JobPosting object. Persistence stores raw_payload separately from the condensed description. Added backend/test-suites/unit-tests/test_vacancy_ai_raw_payload.py to lock this behavior.
- Fixed the exact prompt budget defect and added test_vacancy_description_condensation.py coverage. The two changed Python files are 47 and 51 physical lines; the new raw-payload regression test is 24 lines.
- Added docs/REPOSITORY-STRUCTURE-REVIEW.md. The proposed structure retains the existing domain-oriented backend/frontend layout and proposes one move only: backend/scout/vacancy_ingestion/vacancy_description_ai_provider.py to backend/scout/vacancy_ingestion/vacancy_description_ai_provider.py. No move has been made; review is required before applying it.
- The migration file 0020 exists in backend/database-migrations. Whether it is applied in the Scout database remains unknown.
- AI_ENABLED defaults false. AI remains disabled until the local environment explicitly sets AI_ENABLED=true; no local .env was edited.
- The architecture workflow and mandatory naming/line-limit scripts were inspected. No backend/frontend tests, Ruff, naming check, line-limit check or provider smoke test has been executed in this environment.
- No Vercel operation was performed.

## Evidence and review

Record each checkpoint's changed files, schema/migration impact, tests, commands, CI evidence, known limitations and user review. Status remains **Not started** until implementation begins; it must not be marked Accepted without verified evidence and explicit user acceptance.

### Repository structure Stage 1 move — 2 December 2026

- User approved the single proposed move from `backend/scout/ai/vacancy_description_provider.py` to `backend/scout/vacancy_ingestion/vacancy_description_ai_provider.py`.
- Created the target module with unchanged implementation, updated the import in `vacancy_ai_enrichment.py`, then deleted the old module path. The application import is now `scout.vacancy_ingestion.vacancy_description_ai_provider`.
- Updated `docs/AI-WORKFLOW-INVENTORY.md` and `docs/REPOSITORY-STRUCTURE-REVIEW.md` to reflect the completed move and new ownership boundary.
- The wrapper remains a thin feature-specific delegate to the shared `scout.ai` request/runtime contracts; provider adapters and shared runtime remain in `scout.ai`.
- No schema, migration, configuration, frontend or Vercel changes were made.
- Verification limitation: repository files were updated through GitHub. No local checkout or test runner was available, so backend pytest, Ruff, naming and line-limit checks remain unexecuted. Runtime acceptance is not claimed.

### Extraction-run design review — 2 December 2026

- Re-read the source-of-truth, active milestone, agent instructions, AI working guide and coding standards before continuing.
- Inspected the current extraction routes, admin route registration, source repository, source extraction services, career-page persistence, child-run repository, migration 0002, settings, adapter registry and existing Operations panel/API client.
- Confirmed batch routes can be protected under the existing admin router. The current source listing returns all sources; batch eligibility must explicitly require approved employer + verified source + allowed permission, with a fixed source snapshot.
- Confirmed the existing child-run finish method performs missing-vacancy reconciliation only for complete success/empty results. This invariant must remain unchanged for paused, cancelled, partial, failed and interrupted parent runs.
- Confirmed existing source operations are not resumable mid-request and current adapters return complete result lists. Recommended safe-boundary pause/cancel is to finish the current source and stop scheduling new sources.
- Confirmed vacancy AI enrichment currently runs before persistence and the original provider payload remains in raw_payload. Recommended retaining this order during run-control work to avoid mixing two checkpoints.
- Added repository-backed findings and recommended defaults to docs/EXTRACTION-RUN-OPERATIONS-DESIGN.md. No schema, API, coordinator or UI code was changed.
- Before implementation, the user must approve the parent/overlap policy, eligible source criteria, concurrency defaults and safe-boundary semantics. The deployment's API worker/replica topology must also be confirmed to select a safe database-backed worker lease strategy.
- The active milestone continues to defer scheduler activation. No Vercel operation was performed.

## Extraction batch operations implementation — 2 December 2026

The user approved the repository-backed design defaults. Backend and frontend implementation has started on `dev`.

- Added migration `0023-create-extraction-batches.sql`; it is committed but has not been applied to the database.
- Added parent batch persistence, idempotency, globally exclusive active-run constraint, eligible-source snapshot and nullable child `batch_id`.
- Batch eligibility requires approved employers, verified sources and allowed permission. Eligibility is rechecked immediately before extraction.
- Added bounded scheduling (global 3, per adapter 1), heartbeat, stale-run recovery and graceful-shutdown interruption.
- Added protected batch start/status/pause/resume/cancel API routes. Existing per-source extraction endpoints remain.
- Preserved vacancy lifecycle safety: source-level missing-vacancy reconciliation is suppressed whenever the parent batch is no longer running. Paused sources are retried on resume.
- Replaced the Operations screen's browser-side all-source fan-out with the batch API; added batch controls and a global activity indicator on other workspace pages.
- Added unit tests for scheduler limits, state commands, source eligibility and cancellation reconciliation.
- GitHub Actions on intermediate commits failed during import while batch repository mixins and the source error import were being corrected. Those failures are superseded by subsequent fixes; no passing full-suite result is yet confirmed for the latest tree.
- Migration application, live database behavior, backend suite, naming/line-limit checks, frontend typecheck/build and live extraction smoke tests remain unverified.
- No scheduler or external queue was introduced. Vercel has not been accessed or changed.

### Extraction batch migration application — 2 December 2026

- The user ran the documented migration command from the backend virtual environment: `python -m scout.persistence.migration_runner`.
- The migration runner reported: `Applied migrations: 0023`.
- Migration `0023-create-extraction-batches.sql` is now applied to the configured Scout database. This closes the migration-application checkpoint; it does not by itself verify batch API behavior, PostgreSQL concurrency, pause/resume/cancel, recovery or live ATS extraction.
- Database integration tests and operational smoke tests remain outstanding. They must be run against the dedicated Scout database only, never the Thungatha destination database.
- Vercel was not accessed or changed.

### Shared AI runtime execution controls — 2 December 2026

- Added a process-wide, thread-safe bounded execution slot around shared provider execution. The synchronous runtime uses a bounded semaphore rather than an asyncio semaphore, matching the current synchronous provider adapters and the existing `asyncio.to_thread` logo call path.
- Added configurable retry count and exponential backoff for classified transient provider failures. A provider is retried before the existing configured fallback is attempted; malformed structured output is still rejected without fallback.
- Added `AI_MAX_CONCURRENCY=4`, `AI_MAX_RETRIES=1` and `AI_RETRY_BACKOFF_SECONDS=0.5` settings, with bounded validation in Settings and documented examples.
- Added retry-count response metadata and structured success logs containing provider, model, latency, fallback usage and retry count. Prompts, image bytes and credentials are not logged.
- Added focused tests for transient retry, non-transient no-retry and concurrency-limit enforcement. Updated the existing fallback test to expect the new retry-before-fallback behavior.
- Changed files: `backend/scout/ai/ai_execution_controls.py`, `backend/scout/ai/ai_runtime.py`, `backend/scout/ai/ai_response.py`, `backend/scout/settings.py`, `backend/.env.example`, `backend/test-suites/unit-tests/test_ai_execution_controls.py`, and `backend/test-suites/unit-tests/test_ai_runtime.py`.
- File-limit and naming checks passed on the latest pre-test run. The backend suite then reported 398 passed, 3 skipped and one failed assertion because the pre-existing fallback test still expected one provider attempt. The assertion was corrected to expect one bounded retry followed by fallback. CI for that correction is pending; do not treat this slice as accepted until the rerun passes.
- The first intermediate CI failure also exposed an ordering issue between separate GitHub contents commits (runtime was updated before the response metadata field); the response contract was added in a subsequent commit. The latest branch contains both changes.
- Shared cache unification is not implemented in this slice. Existing vacancy persistence and logo in-process caching remain unchanged; a cache contract and backend policy still need to be designed and tested before replacing them. No database migration or cache persistence behavior was changed.
- No provider live smoke test, database integration test, frontend change, scheduler activation or Vercel operation was performed.

### AI runtime quality-gate correction — 2 December 2026

- The first combined CI run after correcting the retry assertion exposed a separate file-size issue: Ruff formatting expanded `ai_runtime.py` to 110 physical lines.
- Split shared runtime error types into `backend/scout/ai/ai_errors.py` and request-bound validation into `backend/scout/ai/ai_request_validation.py`. The runtime now delegates validation and is 87 lines before the formatting workflow's final pass.
- The latest combined runtime tree includes the response retry metadata, corrected fallback expectation, and the extracted validation/error modules. CI for commit `ce56716e9b2d5808b65e298fce136cb2153e744f` passed: Format repository and Architecture Compliance both succeeded.

### Shared AI execution controls — verification result — 2 December 2026

- GitHub Actions for commit `ce56716e9b2d5808b65e298fce136cb2153e744f`: Format repository passed; Architecture Compliance passed.
- Architecture Compliance completed all gates successfully: backend test suite, file-line limit, naming conventions, employer-branding regression tests, TypeScript typecheck and frontend production build.
- The earlier failed runs were intermediate commits and are superseded by the passing combined commit. The corrected retry test verifies two primary attempts (one retry) followed by one fallback attempt.
- This verifies mocked/runtime behavior and repository quality gates only. It does not verify live Ollama/Gemini/Groq behavior, cross-process concurrency, or a shared persistent cache.
- The shared AI foundation checkpoint remains in progress because cache unification and cache-hit/miss tests are still outstanding.

### Source-level extraction progress visibility — 2 December 2026

- Extended batch reads to return a per-source progress list from the immutable batch source snapshot and each source's latest child extraction-run record.
- Each row reports employer/source identity, adapter, waiting/running/succeeded or recorded failure status, elapsed time, received/inserted/updated counts, and sanitized failure detail.
- Start, current/status, pause, resume and cancel responses now return a consistent progress shape.
- The Operations panel displays source activity and active/waiting counts. The global Jobs/Companies indicator also shows active source count.
- No migration was added; this uses the existing extraction_runs.batch_id and batch_source_id fields from migration 0023, which the user confirmed applied.
- Backend tests, line-limit/naming checks, branding regression tests, TypeScript typecheck and frontend build passed on commit 96286a3fc695ea4ddc60fecebd42fd97fb5dcacc. The latest follow-up commit 4e2401fe661cddd84ccb3ece311b5059fdf5b8e7 adds the repeated-resume response consistency and global active-source count; its Architecture Compliance workflow is still running at time of this note.
- This first increment provides per-source progress, not internal adapter stages or streaming vacancy counts. A single parent current_stage cannot represent up to three concurrently executing sources. Accurate per-source stages require a reviewed persistence contract change and migration; do not infer stages from elapsed time or status.
- Live PostgreSQL concurrency, pause/resume/cancel smoke tests and live ATS extraction remain outstanding. Vercel was not accessed.

### Extraction performance checkpoint — approved scope — 2 December 2026

The user approved benchmarking global concurrency candidates rather than raising the default speculatively, and approved progressive vacancy-chunk persistence. Repository inspection and the implementation plan are recorded in `docs/EXTRACTION-RUN-OPERATIONS-DESIGN.md`, section 13.

Confirmed baseline: source orchestration is already asynchronous (global concurrency 3; per-adapter concurrency 1). Lever and Teamtailor pagination and Workday listing pagination remain sequential; Workday detail retrieval uses concurrency 3. The current source execution persists only after the adapter returns its complete result. In-flight child-run counters already exist in the schema but are not updated during retrieval.

Implementation safeguards: keep source eligibility and adapter rate limits; do not parallelize pagination without a stable provider contract; persist only validated chunks; deduplicate across chunk boundaries; retain committed chunks after partial failure; finalize aggregate counts once; never reconcile missing vacancies unless the final inventory is complete and successful/empty. Global freshness cleanup must not run for every chunk. AI enrichment remains best-effort and is to be measured separately.

No implementation, schema migration, live ATS benchmark, database integration test or production action is claimed by this planning update. A durable per-source stage field would require migration 0024 and remains pending explicit user approval.

### First extraction performance and Operations UI implementation increment — 2 December 2026

- Implemented configurable chunked persistence for ATS adapter results (default 50 vacancies per transaction) after the adapter returns its complete result list.
- Updated in-flight child extraction counters after each committed chunk. The existing Operations source-progress API reads these counters, so received/inserted/updated counts become cumulative while subsequent chunks and AI enrichment continue.
- Moved optional AI enrichment after raw vacancy persistence for ATS adapters. Enrichment runs concurrently within the configured `AI_MAX_CONCURRENCY`, uses the shared provider runtime and existing content-hash cache, and updates only the condensed description. The original provider payload remains stored in `raw_payload`.
- AI failures are logged and leave the original description in place; they do not fail retrieval or prevent persisted vacancies from remaining available.
- Freshness cleanup is no longer invoked for each chunk; it runs once after the source chunk sequence.
- Added scheduler coverage for concurrency candidates 3, 5 and 6 while retaining per-adapter concurrency 1. The default remains 3 until benchmark evidence supports changing it.
- Improved Operations labels and ordering: historical attempt metrics are identified as historical, failed/blocked sources appear first, missing vacancy-count values are distinguished from zero, and batch elapsed/running/waiting counts are visible.
- Added `EXTRACTION_PERSISTENCE_CHUNK_SIZE=50` to `.env.example`.
- Important limitation: adapters still return their full result before chunk persistence starts. This increment does not yet stream page retrieval into persistence. The generic career-page path also remains on its existing persistence flow; it only benefits from bounded concurrent AI enrichment.
- No schema migration, concurrency default increase, adapter pagination parallelism, scheduler activation, production deployment or paid service was introduced.
- Verification is pending. The repository branch cannot be cloned in this execution environment, so no local test, Ruff, formatting, naming or line-limit result is claimed. GitHub Actions must verify the committed changes.

### CI verification — 2 December 2026

- Architecture Compliance passed on implementation commit `544d28b59e03decc0e0c159b7985b678b808ad23`.
- Backend unit and integration suite: **404 passed, 3 skipped, 1 warning**.
- Repository file-line-limit check: passed.
- Repository naming-convention check: passed.
- Employer-branding regression tests: passed.
- Frontend TypeScript typecheck: passed.
- Frontend production build: passed.
- Repository formatting workflow: passed; formatting-only follow-up commit is `a02d32427a6e7b4bb584ea7210ebf716a3cec59d`.
- The first test run exposed a fixture that did not explicitly enable the shared AI provider boundary; the fixture was corrected and the complete rerun passed.
- This CI evidence covers mocked/unit/integration test suites and build checks. Live PostgreSQL batch behavior, public ATS requests, and live Ollama/Gemini/Groq calls remain unverified.

### Adapter-level streaming persistence increment — 2 December 2026

- Introduced an optional callback-based retrieve_stream capability without removing or changing the existing retrieve contract used by legacy callers.
- Lever emits validated pages incrementally; Teamtailor emits validated RSS pages incrementally. Their streaming paths retain cross-page ID checks without accumulating all raw jobs in memory.
- Workday retrieves the listing snapshot, then emits detail results in groups of 20. Existing detail concurrency remains 3; the implementation no longer creates tasks for the entire listing at once.
- Greenhouse and Workable continue to use the compatibility fallback because their current public retrieval path returns one complete response. Their normalized result is handed to the persistence callback and split into bounded DB chunks; this is not claimed as HTTP-level streaming.
- ATS source execution now persists each callback batch immediately, updates in-flight child-run counts after committed transactions, and deduplicates identifiers across batch boundaries. Duplicate or invalid identifiers force a partial result.
- AI enrichment runs from a bounded queue after raw vacancy commits; extraction can continue while enrichment works, and the queue is drained before finalizing the source run.
- Freshness cleanup executes only after a complete successful/empty inventory. Partial, failed or interrupted inventories do not invoke cleanup or missing-vacancy reconciliation.
- Existing retrieve methods remain compatible by collecting callback batches into the original result contract.
- Generic career-page crawling remains on the existing whole-result persistence path and is not yet streaming.
- No migration, new dependency, concurrency increase, scheduler activation, paid service or live ATS request was introduced. Pagination remains sequential; Workday detail concurrency remains 3.
- New mocked tests cover streaming callbacks, later-page failures, callback persistence errors, cross-batch duplicate handling and chunk boundaries. CI is pending; no passing result is claimed until GitHub Actions completes.

### Adapter streaming verification — 2 December 2026

- GitHub Actions Architecture Compliance passed on implementation commit `255ddc84d5419cef75d029d4986ce65328773157`; repository formatting also passed.
- Backend suite: **413 passed, 3 skipped, 1 warning**.
- File-line-limit and descriptive naming checks passed.
- Employer-branding regression, TypeScript typecheck and frontend production build passed.
- The first streaming CI run exposed two regressions: Workday duplicate requisition IDs were no longer detected by the refactored detail batches, and a callback-failure test used a legacy adapter that never invoked the callback. Both were corrected; the complete rerun passed.
- The formatting workflow created follow-up commit `f41434a66cba73bbf6b52e7769e93a9eb40adbb9`.
- This verifies mocked adapter and persistence behavior, not live ATS requests or PostgreSQL transaction behavior.
- Remaining scope: generic career-page crawl persistence still waits for the complete crawl result; Greenhouse and Workable remain single-response adapters; live database/ATS smoke tests remain unverified.

### Generic career-page progressive staging implementation — 2 December 2026

- The user approved a Scout-only, run-scoped staging table to preserve ATS reclassification safety while streaming generic career-page vacancies.
- Added migration `0025-stage-career-page-vacancies.sql`. It stores normalized vacancy payloads keyed by extraction run and external job ID, with an ordered run index and a seven-day cleanup path. The migration file is committed but has **not** been applied to the database.
- CareerPageCrawler now accepts an optional asynchronous batch callback. In callback mode, each page's normalized vacancies are staged as soon as the page is observed; the crawl result retains page metadata and counts but does not retain all vacancy objects in memory.
- CareerPageExtractionService stages callbacks before final classification. If a later page matches a registered ATS source, the existing ATS dispatch path runs and the generic staging rows are deleted. A detected ATS with no registered matching source also discards the generic staging rows.
- Generic inventories are promoted from staging through the existing VacancyChunkWriter in configured bounded chunks. The writer maintains cross-chunk deduplication, progress counters and bounded best-effort AI enrichment. Only a complete inventory can finish successfully/empty and reconcile missing vacancies.
- Partial crawls retain already promoted valid vacancies and finish partial. Missing-location records and duplicate external IDs prevent a complete outcome. Promotion failures retain accurate committed counters and finish partial rather than reporting success.
- Staging rows are deleted after classification/promotion and stale rows older than seven days are cleaned at the start of a new career-page run. Staging is isolated from the live vacancies table and is never published directly.
- Discovery preview reports vacancy counts from streamed page metadata and retains only the first five normalized vacancies as a bounded sample.
- Changed code and migration are committed on `dev`. Automated tests, Ruff/formatting, line-limit and naming checks have **not** yet been run against this increment. GitHub Actions verification is pending. Migration application and live crawl/database tests are not authorized or performed.
- No scheduler, Vercel deployment, production database operation, Thungatha database write, or paid service was introduced.

### Generic crawler bounded-preview follow-up — 2 December 2026

- Retained the discovery preview's existing five-vacancy sample without retaining the full crawl inventory: the batch stager holds at most five sample objects while all other vacancy payloads are stored in PostgreSQL staging.
- Preserved the legacy `persist_crawl_vacancies` function for its existing unit-test and compatibility call sites; the production extraction service uses the new staged-promotion module.
- Added a focused crawler test proving callback-mode observations release their vacancy objects while retaining the accurate per-page count.
- Extracted the bounded HTTP response reader and staging callback/run initialization into focused modules to keep handwritten Python files within the 100-line rule.
- Added an index supporting seven-day stale-staging cleanup. Migration 0025 remains unapplied.
- Latest reviewed commit: `9692d33cedc2b7f0f0655783969eaba46dcd9b73`.
- No GitHub Actions run was returned for the latest commit when queried. The new test, full backend suite, Ruff/formatting, line-limit and naming checks therefore remain unverified. No local checkout/test runner was available in this session.

### ATS delegation cleanup correction — 2 December 2026

- Updated the shared career-page-to-ATS dispatch path to use the staging-aware terminal helper. This ensures staged generic candidates are deleted whether ATS reclassification occurs inside or outside a manual batch.
- The production extraction service retains the legacy persistence function only for compatibility; staged promotion is isolated in its own module.
- Latest implementation commit: `c28932168b4f3c3d9514ed78a61cec2e4f30845c`. GitHub Actions returned no workflow runs for that commit, and no local test runner is available here. Verification remains pending.

### Generic career-page staging follow-up — 2 December 2026

- The user confirmed that local execution of `python -m scout.persistence.migration_runner` reported `Applied migrations: 0025`. Migration 0025 is therefore applied to the user's configured local Scout database. This does not establish that a remote, staging or production database has the migration.
- A code review identified a lifecycle safety issue in ATS reclassification: the generic crawl's delegated extraction run was being finalized with `complete=True`. Because `ExtractionRunRepository.finish` performs missing-vacancy reconciliation for complete successful runs, this could incorrectly mark generic-source vacancies as possibly expired even though the generic crawl was delegated to an ATS source.
- Corrected ATS delegation to finish the generic run as successful but incomplete. The delegated ATS source performs its own complete-inventory reconciliation. Added a focused regression test asserting that the generic run is not marked complete during delegation.
- Changes committed on `dev`: `ccaa3c63632462217c77806652436cd8a9e90c0f` (safety correction) and `ca059509acae050f3ac3425a8dcd9800cda162f6` (regression test).
- Verification remains pending: no local pytest/Ruff/formatting/line-limit/naming command has been executed in this environment. GitHub Actions returned no push-triggered run for the test commit when checked. The migration's local application is user-confirmed; live crawl behavior and PostgreSQL transaction behavior remain unverified.

- Follow-up review found the same completeness flag in the manual-batch delegation branch. Corrected both standalone and batch ATS delegation paths: the generic crawl run is terminal but always incomplete, and the delegated ATS run owns completeness/reconciliation. Added regression coverage for both paths.
- Follow-up commits: `fa8eb8033b342b4bb64f4440c4db7e08912cb063` (batch safety correction) and `ee336798be6aeb2632e237c74b0d3474f0e412e1` (batch regression test).

### Backend test lint cleanup — 3 December 2026

- Reviewed the Ruff report supplied by the user and removed exact duplicate test definitions/import blocks from `test_source_preview_and_extraction_gates.py` and `test_vacancy_geography.py`.
- Corrected the career-page crawler test fixture so its mutable response headers are initialized per instance; removed unused imports.
- Corrected the nested context-manager lint in the AI execution-control test and made implicit JSON-LD test-string concatenation explicit without changing the resulting string values.
- Corrected import ordering in the admin authentication/authorization, employer source API, extraction batch, registry import, vacancy writer/description, Workable, Workday, career-page streaming and related test modules. Removed unused imports identified in the supplied Ruff output.
- These are source edits only. The full Ruff command, backend test suite, formatter, line-limit check and naming check have not been run in this environment. The original report contained 148 findings; only the reviewed findings listed above have been addressed. Do not treat the lint gate as passed.
- Latest known commit from this cleanup sequence: `c301d1e3ad90ef38edcf7b1afbe1ca4091c2849e`. GitHub Actions status has not yet been verified for this cleanup sequence.

- Additional reviewed Ruff findings: replaced `timezone.utc` with `datetime.UTC` and removed two genuinely unused local assignments while preserving both registry-import calls and their side effects.
- Latest cleanup commit before this milestone note: `15988cf8a319a5a72fd60be6d2ca80398055617c`.

### Follow-up repair from local Ruff/pytest output — 3 December 2026

- The user's latest local run reported 130 Ruff errors, 14 formatting differences, and four pytest collection failures. The four collection failures were malformed import blocks in `test_extraction_batch_commands.py`, `test_source_extraction_adapter_registry.py`, `test_vacancy_description_condensation.py` and `test_workday_diagnostic_components.py`.
- Root cause: the earlier automated import cleanup preserved fragments of multiline imports in these four files. This was an error in the cleanup, not a pre-existing project defect. The files have now been rewritten with complete import blocks and their original test bodies retained.
- The AI concurrency test was also corrected to use three combined context managers, ensuring the second bounded slot acquisition is asserted to raise while the first slot remains held.
- Latest repair commit: `fd163b4c0bcf3b771833442a86b00b852f3c1a81`.
- The user's pasted output is from before these repairs. The repaired files have been reviewed through the GitHub file contents, but pytest collection, Ruff, formatting, line-limit and naming checks have not yet been rerun. The remaining reported lint findings are not considered resolved.

### AI usage inventory — initial evidence snapshot — 3 December 2026

- Added `docs/AI-USAGE-INVENTORY.md` from inspected `dev` implementation files. It records the two code-verified AI capabilities: vacancy description structuring and employer-logo candidate assessment; both use the shared provider runtime.
- Confirmed provider adapters for Ollama, Gemini and Groq are isolated under `scout/ai/provider_adapters/`. The inspected feature consumers do not call provider SDKs directly.
- Recorded the current cache split: vacancy descriptions use the PostgreSQL `ai_enrichment_cache`; logo assessments use a bounded process-local cache. Their key identities differ and neither currently shares a cache contract/schema-version policy.
- Employer/local discovery, careers/ATS discovery, employer/source classification assistance, vacancy classification and AI-assisted extraction are recorded as planned or not code-verified, not as implemented capabilities.
- This is an initial evidence snapshot, not completion of workstream E. The repository-wide recursive AI-reference/dependency audit and review of all discovery workflows remain open. No code, schema or runtime behavior changed in this documentation increment; no tests were run.
- Next bounded implementation target: design and test a shared task/schema-aware AI cache contract that preserves the existing best-effort behavior and does not make database availability a prerequisite for deterministic extraction.

### Shared AI cache identity — first implementation increment — 3 December 2026

- Added `scout.ai.ai_cache_keys.build_ai_cache_key`, a shared deterministic SHA-256 key builder with length-delimited task, prompt-version, schema-version, content and context fields. Length delimiting avoids ambiguous concatenation boundaries.
- Migrated vacancy-description and employer-logo cache lookups to the shared key builder. Both keys now include an explicit task namespace and schema version; logo keys also include normalized employer context and MIME type.
- Added focused tests for stable keys, task/prompt/schema/context isolation and binary image content in `test_ai_cache_keys.py`.
- This is a cache-identity increment only. The vacancy cache remains PostgreSQL-backed and the logo cache remains process-local; no shared storage backend, TTL/eviction policy, cache metrics or cross-process logo cache was introduced. Existing vacancy cache rows use the old key format and will no longer be cache hits; they are left intact rather than deleted.
- No migration, external provider call or database operation was performed. GitHub Actions Architecture Compliance was queued for commit `ea9a223711ffde97fc2b1d771c58b04b2f4311c7`; its result is pending. No local test runner is available in this execution context, so tests are not claimed as passed.
- Remaining design work: define a typed task/schema-aware cache interface and decide whether both capabilities should use the existing Scout database or retain different backends behind the same contract. Preserve best-effort behavior when cache storage is unavailable.

### Shared typed AI cache contract — 3 December 2026

- Added `scout.ai.ai_cache.AIResultCache`, a provider-neutral cache protocol with typed Pydantic result validation, plus a thread-safe bounded LRU in-memory implementation.
- Added `scout.ai.postgres_ai_cache.PostgresAIResultCache`, an adapter over the existing Scout `ai_enrichment_cache` table. No migration was required; the existing table contract is retained.
- Migrated logo assessment to the shared in-memory cache and vacancy description enrichment to the shared PostgreSQL adapter. Both now use the same cache contract and task/prompt/schema/input/context key builder while retaining their existing storage characteristics.
- Added focused cache tests for typed round-tripping, invalid schema misses, bounded LRU eviction, stable identities and task/prompt/schema/context separation. Existing vacancy cache tests continue to exercise the persistent adapter through their fake connection.
- No cache storage migration or database operation was performed. Legacy vacancy cache rows with old hashes remain untouched and naturally miss under the new key namespace.
- GitHub Actions Architecture Compliance and Format Repository are running for the cache-contract integration commit `e22aa1fe57d893c8d4b49b6a8f029225dbb2ccf0`; do not mark this increment verified until that run completes. The prior cache-key-only increment passed both workflows and reported 418 backend tests passed, 3 skipped, 1 warning, plus line-limit, naming, employer-branding, TypeScript and frontend build checks.
- Live provider requests and live PostgreSQL cache behavior remain unverified.

### Repository and AI audit close-out — 3 December 2026

- Retrieved the full recursive `dev` Git tree with `truncated=false`: 624 entries, 565 files and 59 directories. This supersedes earlier 566-path counts in historical notes.
- The current repository boundaries are documented in `docs/REPOSITORY-STRUCTURE-REVIEW.md`: root project governance; backend application, migrations, registries, diagnostics, maintenance and explicit test suites; frontend feature-oriented application; docs; milestones; scripts; and GitHub workflows. The existing backend domain folders and frontend feature folders have clear ownership. No broad restructure or speculative directory move is justified.
- The only approved path move remains the completed vacancy-specific AI wrapper move from `scout/ai` into `scout/vacancy_ingestion`. New cache contract/key/storage-adapter modules are correctly located in `scout/ai`; domain prompts and policies remain in their feature domains. No additional file moves are proposed.
- Updated `docs/AI-WORKFLOW-INVENTORY.md` with the current shared cache contract and adapter split. Employer/local discovery, careers/ATS discovery, employer/source classification assistance, vacancy extraction/classification remain planned or not code-verified AI workflows; they were not falsely labelled implemented.
- Removed the duplicate `docs/AI-USAGE-INVENTORY.md` created during this work and retained the repository's established `docs/AI-WORKFLOW-INVENTORY.md` as the single inventory.
- The source-level extraction batch coordinator, pause/resume/cancel operations, per-source progress, bounded source concurrency, ATS streaming persistence, generic career-page staging, partial-run reconciliation safeguards and graceful shutdown hooks are present on `dev`. Manual retrieval remains the only trigger; scheduler activation remains explicitly out of scope.
- Remaining evidence boundary: live PostgreSQL concurrent batch/pause/resume/cancel/recovery smoke tests and live ATS/provider requests have not been run. These are not replaced by mocked CI. No production database, Thungatha destination, scheduler, Vercel deployment or paid resource was touched.

### Final implementation and verification review — 3 December 2026

**Implementation status: complete on `dev`; milestone status: In review.** The acceptance evidence below is based on the current branch and the completed GitHub Actions run.

- **A — Shared AI foundation:** Ollama, Gemini and Groq remain behind the shared provider registry/runtime. The runtime provides request validation, structured schema validation, bounded provider concurrency, timeout, transient retry/backoff, primary/fallback routing and safe provider/model/latency/retry logging. Both active feature consumers use the shared runtime. Added a shared typed `AIResultCache` protocol, a bounded 128-entry thread-safe in-memory LRU, and a PostgreSQL adapter over the existing Scout cache table. Shared cache keys include task, prompt version, schema version, content and context. PostgreSQL cache capacity is configurable through `AI_CACHE_MAX_ENTRIES` (default 10,000); cache hit/miss events are logged at debug level. Vacancy AI bullets now require a verbatim source quote; the quote is checked against the original normalized source before a result is cached or rendered, and cached results are revalidated. The original description remains in `raw_payload`; unsupported evidence or provider failure retains the source description.
- **B — Run lifecycle:** Durable parent extraction batches, idempotent start, one-active-run database constraint, safe-boundary pause/resume/cancel, worker heartbeat, stale-run interruption and bounded application shutdown are implemented. Successful completed child sources are skipped on resume; committed vacancy upserts remain idempotent. Interrupted/partial/cancelled work is incomplete and cannot reconcile missing vacancies.
- **C — Progressive persistence:** ATS retrieval callbacks persist validated chunks during extraction for Lever, Teamtailor and Workday; Greenhouse/Workable remain documented single-response compatibility paths. Generic career-page crawling stages per-page normalized vacancies and promotes bounded chunks. Duplicate IDs, missing locations, failed pages and partial runs prevent completeness/reconciliation. AI enrichment remains best-effort after raw persistence for ATS and does not hold raw vacancies out of persistence.
- **D — Operations UI:** The existing Operations panel exposes batch start/pause/resume/cancel, bounded polling, aggregate and per-source progress, and sanitized failures. The app shell shows a compact extraction indicator on workspace pages; terminal completion refreshes workspace data. No separate Operations page or WebSocket infrastructure was introduced.
- **E — AI inventory:** `docs/AI-WORKFLOW-INVENTORY.md` distinguishes the two active AI invocations from planned employer/local discovery, careers/ATS discovery, classification, vacancy extraction and normalization workflows. The latter remain non-AI deterministic workflows today; no unsupported AI capability is claimed. Disabled-AI and deterministic fallback behavior is documented.
- **F — Repository structure:** `docs/REPOSITORY-STRUCTURE-REVIEW.md` records current ownership, the target structure, naming/line-size rules and the reviewed file-move map. The single approved vacancy-wrapper move is complete. The full recursive tree was rechecked on `dev`: 630 entries, 571 files and 59 directories, `truncated=false`. No broad reorganisation was justified; cache infrastructure was placed in the existing AI domain and feature-specific policy stayed in its domain.

**Automated verification:** GitHub Actions Architecture Compliance and Format Repository passed on implementation commit `2a6eae50d5c00596c17579f4e35e1174fbffbd68`. Backend unit/integration suite: **427 passed, 3 skipped, 1 warning**. File-line-limit check passed (all scanned source files <=100 physical lines); naming-convention check passed; employer-branding regression tests passed; frontend TypeScript typecheck passed; frontend production build passed; repository formatting passed.

**Not performed / remaining evidence limits:** No live Ollama, Gemini or Groq request was made. No live PostgreSQL concurrent batch/pause/resume/cancel/recovery smoke test was run. The local state of migration 0020 for the AI cache was not inspected or modified in this session. No public ATS smoke test, production database write, Thungatha destination write, scheduler activation, Vercel deployment or paid resource provisioning occurred. The source-quote check establishes quote traceability, not semantic entailment of every generated bullet; AI output remains optional enrichment and the original source payload remains authoritative.

**Acceptance boundary:** The implementation and automated quality gates are complete. This milestone is marked **In review**, not Accepted, because the repository instructions require explicit user acceptance. Review the completed implementation and decide whether to accept the milestone; live provider/database smoke tests can remain a separately approved operational verification step.

## Operating-model correction — 3 December 2026

The 3 December company-inclusion decision in `THUNGATHA-SCOUT-SOURCE-OF-TRUTH.md` supersedes the earlier source-eligibility design recorded in this milestone. Only companies deliberately added by the administrator are registered. Every registered source is immediately included in extraction batches. Employer approval, source verification, permission, activation and batch eligibility checks are not part of the current product. Operational source health and extraction outcomes are diagnostic only.

The implementation review found that `source_extraction_execution.py` still called `get_eligible_by_id()` for batch runs, although `EmployerSourceRepository` exposes only `get_by_id()`. This caused every source in an extraction batch to fail with `AttributeError` before adapter retrieval. The obsolete eligibility layer is removed, batch and direct extraction now use the same registered-source lookup, and migration 0027 removes the review/permission columns reintroduced by migration 0026 without rewriting historical migrations.

Automated verification completed through GitHub Actions for code commit `ab34bb3fb90ee40783d9a913d2b30713e5830160`:

- Architecture & Quality Gates (run 2436): backend suite **427 passed, 3 skipped, 1 warning**; file line-limit check passed; naming-convention check passed; employer-branding regression tests passed; frontend TypeScript typecheck passed; frontend production build passed.
- Format repository (run 2371): Prettier and Ruff formatting completed successfully. The workflow created formatting commit `c6a0e874775ce9f05dfb3e4550aefa9f7d77f25c`.

The current `dev` branch includes the fix and formatting commit. No local Scout Supabase migration was applied and no live ATS extraction batch was started. Live source retrieval and post-migration database verification remain outstanding. The correction remains in review; do not mark the special milestone Accepted based on CI alone.

## Decision addendum — incremental post-extraction AI workload (4 December 2026)

The separate SPECIAL-POST-EXTRACTION-CLEANING milestone owns the post-extraction cleaning contract. The shared AI runtime and cache are infrastructure; their existence does not mean every extraction must invoke AI or that every stored vacancy should be re-enriched.

- The first post-extraction rollout performs deterministic classification over the existing Scout vacancy population. This backfill must not automatically send every eligible historical vacancy to AI if it already has a successful cleaning result for the same normalized content fingerprint and prompt/schema version.
- After backfill, AI work is incremental and limited to eligible new or materially changed vacancy content without a matching successful result, plus explicitly requested retries/reprocessing.
- Routine extraction frequency, run IDs, last_seen_at and last_checked_at do not invalidate a successful cleaning result.
- AI failure is isolated to the affected vacancy. Retry only failed/invalid items; do not replay the entire extraction batch or full database.
- Preserve deterministic extraction and persistence when AI is disabled, unavailable, rate-limited or over budget. Do not let post-extraction AI availability become a prerequisite for storing valid raw source records.

This addendum defines the workload boundary; it does not claim that the post-extraction queue, its persisted state or its AI cleaning contract are implemented.
