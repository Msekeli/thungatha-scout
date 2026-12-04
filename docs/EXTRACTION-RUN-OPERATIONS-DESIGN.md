# Extraction Run Operations — Design Proposal

**Status:** Batch implementation present on dev; migration 0023 applied; source-level progress visibility added; stage-level instrumentation pending  
**Reviewed:** 2 December 2026  
**Branch:** dev

## 1. Existing implementation

- The existing Operations experience is IngestionOperationsPanel. Keep extending it; do not add another page.
- A manual retrieval currently calls each source's POST /sources/{source_id}/extract endpoint. The frontend starts all configured sources concurrently with Promise.allSettled.
- Each source attempt is stored in extraction_runs. The record starts with outcome=running and is updated after retrieval and persistence. There is no parent record for the all-sources manual operation.
- SourceExtractionService retrieves the adapter's complete result, performs optional AI enrichment, then upserts the result in one transaction. CareerPageExtractionService records crawl observations and persists its resulting vacancy set; it does not expose progressive vacancy batches.
- The UI uses a local React extracting boolean. It does not poll durable progress or show a global activity indicator on other pages.
- ExtractionRunRepository.finish only reconciles missing vacancies for complete success/empty outcomes. Partial and failed runs do not mark missing vacancies; preserve this invariant.
- The schema has no durable pause/cancel requests or abandoned-run recovery. A process interruption can leave an outcome=running row indefinitely.

## 2. Proposed ownership model

Keep the existing extraction_runs table as the source-level child record to preserve current history and API contracts. Add a parent extraction_batches table representing one administrator-triggered all-sources operation.

The parent owns:

- durable lifecycle state and transition timestamps;
- the source snapshot/count for that operation;
- aggregate source and vacancy counts;
- pause/cancel requests and heartbeat;
- idempotency key and sanitized terminal detail.

Each existing extraction_runs row is linked to its parent by a nullable batch_id. Legacy per-source calls remain valid with batch_id NULL. Child rows continue to own adapter outcome, completeness, per-source counts, stage and sanitized error detail.

Suggested parent states:

- queued
- running
- pause_requested
- paused
- cancel_requested
- cancelled
- succeeded
- partial
- failed
- interrupted

Terminal states are succeeded, partial, failed, cancelled and interrupted. State changes must be validated centrally and terminal transitions must be idempotent.

## 3. Execution policy

- The backend owns orchestration. The browser must not fan out requests to every source.
- Start one durable parent run, snapshot the eligible source IDs, then process sources through bounded global and per-adapter concurrency. Begin with conservative limits; do not start every source simultaneously.
- A duplicate start request with the same idempotency key returns the existing parent run. A partial unique index prevents overlapping active manual runs unless a later reviewed policy explicitly allows them.
- Persist validated vacancy chunks in separate transactions while the parent remains active. Existing adapters currently return complete lists, so chunked persistence can be introduced first without claiming streaming retrieval. True adapter streaming requires a separate reviewed contract change.
- AI enrichment must be best-effort and must not prevent deterministic vacancy retrieval/persistence. Confirm how original descriptions are preserved before changing enrichment order or persistence fields.
- Only a complete successful source inventory may reconcile missing vacancies. Paused, cancelled, partial, failed or interrupted work must never perform missing-vacancy reconciliation or expiry.
- Resume skips completed source children and continues remaining sources. Upserts remain idempotent by source_id + external_job_id.
- Pause is observed at a safe source/batch boundary. Allow the current bounded operation to finish before pausing; do not start another source. Cancellation similarly stops scheduling new work, preserves committed batches and produces an explicit cancelled result.
- This first design does not promise mid-request adapter suspension. If a single source cannot finish within the configured request/runtime bounds, it must return a truthful partial/failure outcome.

## 4. Recovery and shutdown

- The coordinator owns in-process tasks and a durable parent heartbeat.
- On startup, detect active parent runs whose worker is no longer attached. Mark them interrupted rather than silently resuming unsafe work. Preserve already committed child/source results.
- On Ctrl+C or application shutdown, stop scheduling new sources, request bounded cancellation, await in-flight work within a configured grace period, persist interrupted/cancelled outcomes and release resources.
- Never leave a parent run indefinitely active. Recovery must not call missing-vacancy reconciliation.
- The first release remains manually triggered. Do not add a scheduler or external queue.

## 5. API proposal

Keep routes under the existing admin-protected application API.

- POST /extraction-batches — start one all-sources manual run; accept an idempotency key.
- GET /extraction-batches/{run_id} — retrieve parent and source progress.
- GET /extraction-batches/current — retrieve the active run, if any.
- POST /extraction-batches/{run_id}/pause — request pause.
- POST /extraction-batches/{run_id}/resume — resume a paused run.
- POST /extraction-batches/{run_id}/cancel — request cancellation.

Keep existing per-source extraction and history endpoints for compatibility. Decide whether the Operations screen should call only the batch endpoint or whether a separately supported single-source batch mode is also needed.

## 6. Operations UI behavior

- Extend IngestionOperationsPanel with parent-run status, current source/stage, elapsed time, source counts, vacancy counts and actionable sanitized errors.
- Show Start, Pause, Resume and Cancel only when valid for the current state. Show pending request feedback and disable invalid actions.
- Poll the parent status at a bounded interval only while active; clean up polling on terminal state/unmount.
- Add a compact global activity indicator to the existing app shell on Jobs and Companies pages. Do not replace page data or reload while the run is active.
- Refresh affected workspace data once the parent reaches a terminal state.
- Preserve the current page, filters and loaded content during execution.

## 7. Migration and implementation sequence

1. Add and test parent batch persistence, state transition validation, idempotency and active-run exclusion. Add nullable batch_id and source stage/heartbeat fields to extraction_runs.
2. Implement the coordinator and bounded source scheduling. Keep existing source extraction service as the source-level execution boundary.
3. Add safe batch persistence and source-level progress updates. Confirm no partial/failed path can reconcile missing vacancies.
4. Add pause/resume/cancel at safe boundaries and startup/shutdown recovery.
5. Add protected API endpoints and idempotent command handling.
6. Update the existing Operations panel, app-shell activity indicator and bounded status polling.
7. Test concurrent start attempts, duplicate idempotency keys, every valid/invalid state transition, pause/resume, cancellation, shutdown, crash recovery, partial persistence, and no-expiry guarantees.

## 8. Decisions still requiring review

- Confirm the parent table name and whether one active manual batch is the intended concurrency policy.
- Confirm safe-boundary pause/cancel semantics: finish the current source before stopping new source work.
- Confirm whether a run should include all registered sources or only active/eligible sources.
- Confirm the initial global and per-adapter concurrency limits.
- Confirm whether AI condensation should remain in the source pipeline after raw persistence or move to a post-persistence enrichment stage. Preserve original source descriptions either way.

No database migration or execution-control code should be implemented from this proposal until these boundaries are reviewed against the complete repository tree and existing persistence behavior.

## 9. Repository-backed review findings and recommended defaults — 2 December 2026

The proposal was checked against the current `dev` implementation and the source-of-truth rules.

### Confirmed implementation constraints

- `source_extraction_routes` is included by `vacancies.py`, and `router_registration.py` registers the vacancies router with `require_admin`. New batch endpoints should be registered under this same protected router.
- `EmployerSourceReadOperations.list_all` currently returns every source without eligibility filtering. `SourceExtractionService.extract_source` loads a source by ID but does not itself enforce employer approval, source verification or permission status. Do not copy this behavior into the batch source snapshot.
- The source-of-truth requires administrator-confirmed employer/source onboarding. For a batch, the eligible snapshot should therefore require employer status `approved`, source status `verified`, and source permission status `allowed`. Preserve the snapshot on the parent so later source changes do not silently change the run's scope.
- The existing child table has source-level outcomes and the `finish` method reconciles missing vacancies only for complete `success`/`empty` results. Preserve this behavior; parent pause/cancel/partial/interrupted states must never trigger reconciliation.
- ATS extraction currently persists one source result in one transaction. Career-page crawling persists observations and then its vacancy result. Existing adapters return complete lists; do not describe the first implementation as streaming retrieval.
- The vacancy AI enrichment currently runs before vacancy persistence. The original provider payload is stored separately in `raw_payload`, and a regression test covers that contract. Keep the current enrichment placement in this run-control checkpoint; do not combine it with a persistence redesign.
- The current extraction service creates its own child run. The batch coordinator will need an explicit batch context passed into the source execution boundary so child rows link to the parent without changing legacy per-source calls.

### Recommended defaults for approval

| Decision                | Recommended default                                                                                   | Reason                                                                                                                                                                      |
| ----------------------- | ----------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Parent record           | `extraction_batches`                                                                                  | Explicitly represents one administrator-triggered all-sources operation while preserving `extraction_runs` as source-level history.                                         |
| Overlap policy          | One active manual batch globally                                                                      | Prevents duplicate concurrent all-source retrieval and makes pause/resume/cancel semantics unambiguous. Enforce in PostgreSQL, not only in process memory.                  |
| Source scope            | Snapshot sources where employer is `approved`, source is `verified`, and permission is `allowed`      | Matches the source-of-truth onboarding and permission boundaries. Keep legacy single-source endpoints unchanged in this checkpoint.                                         |
| Global concurrency      | 3 source operations                                                                                   | Conservative and consistent with the existing crawler default concurrency of 3. Make configurable.                                                                          |
| Per-adapter concurrency | 1 source per adapter key                                                                              | Avoids bursts against a single ATS/provider and simplifies safe pausing. Make configurable.                                                                                 |
| Pause/cancel boundary   | Finish the current source operation; schedule no next source after the request is observed            | Existing adapters are not resumable mid-request. Avoid claiming mid-source pause.                                                                                           |
| Resume behavior         | Skip complete successful/empty sources; retry partial/failed/incomplete sources as new child attempts | Preserves committed work and historical attempts while allowing recovery of unfinished sources.                                                                             |
| AI enrichment           | Keep current best-effort enrichment before persistence                                                | Raw provider payload is retained separately; a post-persistence AI redesign is not required for run control.                                                                |
| Scheduling              | Manual batch only in this milestone                                                                   | The active milestone explicitly defers scheduler activation. The source-of-truth describes a future target cadence; it is not permission to activate it in this checkpoint. |
| Recovery                | Mark stale parent leases `interrupted`; never auto-resume after process loss                          | Safer than silently continuing work whose in-flight request/transaction outcome may be unknown.                                                                             |

### One implementation dependency still requiring inspection before coding

The coordinator will execute inside the backend application process, but the deployment's API worker/replica topology must be confirmed before choosing the lease/worker ownership mechanism. A process-local task alone is insufficient if multiple API workers or replicas can receive requests. The implementation must use a database-backed ownership/lease or an explicitly verified single-worker deployment model. Do not mark a run interrupted merely because another API process starts.

No schema or execution-control code has been changed in this review. The defaults above are recommendations, not approved product decisions.

## 10. Implementation checkpoint — 2 December 2026

The user approved the recommended defaults in section 9. The following implementation is now present on `dev`:

- Migration `0023-create-extraction-batches.sql` creates the durable parent table, enforces one active batch globally, and adds nullable `batch_id` to source-level `extraction_runs`.
- The parent stores the eligible source-ID/adapter snapshot, idempotency key, state, progress counters, current source/stage, worker token, heartbeat and terminal detail.
- Batch source selection requires employer `approved`, source `verified`, and permission `allowed`. Eligibility is checked again immediately before source execution. Legacy per-source extraction remains available.
- The coordinator schedules up to three sources concurrently and no more than one source per adapter by default. Both limits are configurable.
- Start requests require an `Idempotency-Key`. A database partial unique index prevents overlapping active batches.
- Protected admin endpoints now expose start, current/latest status, status by ID, pause, resume and cancel.
- Pause/cancel stop scheduling new sources and allow in-flight source operations to finish. Source-level lifecycle reconciliation is suppressed if the parent is no longer `running`; a paused source is retried on resume.
- Heartbeats and stale-run recovery mark abandoned parent/child attempts interrupted. Application shutdown marks incomplete active batches interrupted and waits for in-flight work within the configured grace period.
- The Operations panel now uses the batch API instead of browser-side `Promise.allSettled` fan-out. It displays batch progress and controls; Jobs and Companies pages show a compact activity indicator. Workspace data refreshes after a terminal result.

### Remaining verification and scope

- Migration 0023 was applied to the configured Scout database by the user on 2 December 2026; the migration runner reported `Applied migrations: 0023`. This confirms schema application, not live batch execution.
- The backend unit/ integration suite and frontend typecheck/build must pass on the latest commit. GitHub Actions runs from earlier intermediate commits failed during Python import while the repository mixin wiring and source-error import were being corrected; those failures are not evidence of a passing final implementation.
- The existing test assertion for export ordering was corrected to match the repository's current freshness-based SQL ordering.
- No automated schedule or external queue was introduced. The batch worker is process-owned and uses database state/heartbeat for recovery.
- No live provider smoke tests or database concurrency tests have been run.

## 11. Verification update — 2 December 2026

The latest dev tree was checked by GitHub Actions on commit `be2a72325f5fbcb95dc76e5753a3636cddd88765`.

- Repository file-line-limit check: passed.
- Repository naming-convention check: passed.
- Backend test suite: **396 passed, 3 skipped, 1 warning**.
- Frontend branding regression test: passed.
- TypeScript typecheck: passed.
- Vite production build: passed.
- Repository formatting workflow: passed.

A batch-source identity column was added to source-level runs so delegated career-page/ATS attempts can be attributed to the original source in the batch snapshot. Career-page discovery now avoids dispatching a duplicate ATS retrieval when that ATS source is already included in the batch; an out-of-snapshot match is recorded as blocked.

Still unverified: live concurrent batch execution against PostgreSQL, API-level pause/resume/cancel smoke tests, and live ATS extraction. Automated checks do not substitute for those runtime checks.

## 12. Source-level extraction progress visibility — 2 December 2026

The Operations experience now exposes the latest child extraction attempt for every source in the batch snapshot.

- `GET /extraction-batches/current` and `GET /extraction-batches/{id}` include a `source_progress` array, built from the batch's immutable source snapshot and the latest child `extraction_runs` row for each `batch_source_id`.
- Each source reports its employer, adapter, source URL, state (waiting, running, succeeded or the recorded failure outcome), elapsed duration, received/inserted/updated counts and sanitized failure detail.
- Start, pause, resume and cancel responses return the same progress shape so the UI does not temporarily lose source rows after an action.
- The Operations panel shows completed/succeeded/failed/running totals and a per-source list. The Jobs/Companies global activity indicator also shows the number of active sources.
- This uses the existing `extraction_runs` and migration 0023 schema; no new database migration was introduced.
- Repository quality gates passed on commit `96286a3fc695ea4ddc60fecebd42fd97fb5dcacc`: backend suite, line-limit/naming checks, employer-branding tests, TypeScript typecheck and frontend build. A subsequent response-consistency fix and global active-source indicator passed Architecture Compliance on commit `4e2401fe661cddd84ccb3ece311b5059fdf5b8e7`.
- This is source-level progress, not streaming vacancy-level progress. Existing adapters return complete result lists, and the child run only records counts when the source attempt finishes. The batch's single `current_stage` remains coarse and cannot accurately describe multiple concurrent source stages.
- No ETA is shown because there is not enough reliable historical duration data to produce one. No progress percentage is fabricated within an individual source.
- Live PostgreSQL batch execution and live ATS extraction remain unverified. Vercel remains untouched.

## 13. Extraction performance and progressive persistence checkpoint — 2 December 2026

**User-approved scope:** benchmark concurrency rather than selecting a higher limit without evidence; persist validated vacancy chunks as retrieval progresses. Preserve all source eligibility, source identity, completeness, deduplication, idempotency, and lifecycle reconciliation safeguards.

### Repository-backed baseline

- The batch scheduler already uses asynchronous tasks, with configured global concurrency defaulting to 3 and per-adapter concurrency defaulting to 1.
- The source adapters are asynchronous, but retrieval strategies differ: Greenhouse and Workable use a single response; Lever and Teamtailor paginate sequentially; Workday paginates its listing sequentially and retrieves job details with an internal concurrency limit of 3.
- The current extraction service waits for the adapter's complete `ATSAdapterResult`, optionally enriches its full vacancy list, and only then persists the list.
- `extraction_runs.jobs_received`, `jobs_inserted`, and `jobs_updated` already exist and can represent in-flight cumulative counters. The current progress query reads these values while a child run is still marked `running`.
- `VacancyIngestionOperations.upsert_batch` currently invokes global freshness-retention cleanup on every call. This must not be repeated for every progressive chunk.
- The unique constraint on `(source_id, external_job_id)` and the upsert operation provide idempotent writes. Source-level missing-vacancy reconciliation occurs in `ExtractionRunRepository.finish` only when the child result is complete and successful/empty. Batch stop states suppress that reconciliation.
- Current per-source progress has no durable stage field. The batch-level `current_stage` is singular and cannot accurately describe multiple concurrent sources.

### Execution plan

1. Add deterministic concurrency benchmark coverage for candidate global limits 3, 5, and 6. Keep per-adapter limit at 1 initially. Record throughput, maximum active tasks, per-adapter concurrency, and completion/failure counts using controlled delayed fake adapters.
2. Add an opt-in, bounded live benchmark procedure for one approved representative source per adapter only after the user explicitly approves live requests. Do not use synthetic benchmark results as proof of public ATS capacity or rate limits.
3. Keep pagination sequential unless the provider contract supplies a stable total/snapshot guarantee that makes concurrent page retrieval safe. Do not speculate parallel page offsets for cursorless or mutable inventories.
4. Introduce a progressive adapter-result callback/stream contract. Adapters emit only normalized, validated batches; the source execution layer persists each batch in its own bounded transaction and updates cumulative in-flight child-run counters.
5. Preserve source identity and deduplication across chunk boundaries. Duplicate or malformed identities make the inventory incomplete; they must not be silently dropped and then reported as a complete inventory.
6. Finalize each source exactly once with aggregate counts and the adapter's final completeness/outcome. Partial or interrupted retrieval may retain already persisted valid vacancies, but must not reconcile missing vacancies or report success.
7. Move global freshness-retention cleanup out of the per-chunk write path and preserve its existing policy. Run it at most once at a suitable source/batch boundary, with regression tests proving chunks do not repeatedly invoke it.
8. Keep AI enrichment best-effort. Measure its contribution separately; do not let enrichment failure prevent raw vacancy persistence or weaken source completeness rules.
9. Extend the Operations UI to display cumulative in-flight counts from persisted child-run counters. Per-source stage labels require a durable child-run stage field; that schema change is pending explicit user review before migration 0024 is created.

### Required tests and quality gates

- Scheduler concurrency candidates respect global limits and per-adapter limits; all scheduled sources eventually receive an attempt unless pause/cancel is requested.
- Chunk callbacks preserve ordering where required, cumulative counters, bounded transaction sizes, and cross-chunk identity deduplication.
- A failure after one or more chunks retains committed valid vacancies, marks the source partial/failed, and never performs missing-vacancy reconciliation.
- Only complete successful/empty results reconcile missing vacancies; baseline behavior remains unchanged.
- Re-running an incomplete source is idempotent and does not duplicate vacancies.
- Retention cleanup is not invoked once per chunk; freshness policy and existing expiry tests remain unchanged.
- Adapter pagination caps, duplicate detection, malformed payloads, rate limits, and transient failures remain covered.
- Run the backend unit suite, file-line-limit and naming checks, employer-branding regressions, TypeScript typecheck, frontend production build, and formatting workflow.
- Database integration, real ATS load benchmarks, and live provider verification remain opt-in; do not run them against the user's configured database or public sources without explicit approval.

### Review boundary

No concurrency default is increased by this plan. No adapter-specific rate limit is raised. No migration is created by this plan. The per-source stage column and migration 0024 require separate user approval. Vercel and production deployment remain out of scope.

## 14. First performance and dashboard implementation increment — 2 December 2026

The following implementation has been committed for verification:

- ATS source execution now persists the normalized adapter result in configurable chunks (`EXTRACTION_PERSISTENCE_CHUNK_SIZE`, default 50) rather than one large vacancy transaction.
- Each committed chunk updates the existing child extraction-run counters, so the Operations source-progress panel can show cumulative received/inserted/updated counts while AI enrichment is still running.
- Global freshness cleanup is suppressed for individual chunks and executed once after the source's chunk writes, preserving the existing freshness policy.
- Raw provider payloads and normalized source descriptions are persisted before optional AI enrichment. AI then runs with bounded thread concurrency using the existing shared AI runtime, persistent content-hash cache and structured `requirements`, `preferred_qualifications` and `benefits` contract. Only the condensed description is updated; `raw_payload` remains the source evidence.
- AI provider/cache failure leaves the original persisted description intact and does not turn a successful retrieval into a failed extraction.
- The scheduler test now exercises global concurrency candidates 3, 5 and 6 while retaining the per-adapter limit of 1. The configured default remains 3 pending measured results.
- Operations dashboard history metrics are labelled as historical, sources needing attention sort first, active vacancy counts distinguish unavailable values from zero, and the batch panel shows elapsed time and waiting/running source counts.

### Explicit limitations of this increment

- ATS adapters still return a complete `ATSAdapterResult` before the first persistence chunk is written. This is chunked persistence after retrieval, not yet page-by-page streaming retrieval. True adapter callbacks/streaming require a separate adapter-contract change and adapter-by-adapter regression coverage.
- The generic career-page path still uses its existing crawl-result persistence flow. Its AI enrichment now benefits from bounded concurrent processing, but raw-first chunk persistence has not yet been migrated to that path.
- Per-source internal stage labels and dedicated AI-enrichment counters are not yet persisted. The current progress counters show chunked source persistence, not a fabricated retrieval/AI stage.
- The existing AI contract renders structured essential requirements, preferred requirements and explicit benefits into the vacancy description. A separate typed database/API representation and a distinct original-posting URL field have not been introduced; the original provider payload and application URL remain preserved.
- CI verification passed on implementation commit `544d28b59e03decc0e0c159b7985b678b808ad23`: backend 404 passed, 3 skipped, 1 warning; line-limit and naming checks; employer-branding tests; TypeScript typecheck; frontend production build; and repository formatting. Live PostgreSQL, ATS and provider smoke tests remain outstanding.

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

## 15. Adapter streaming implementation increment — 2 December 2026

- Added an optional callback-based retrieve_stream capability while retaining the existing retrieve contract for preview and other legacy callers.
- Lever emits each validated postings page after cross-page ID validation. Teamtailor emits each validated RSS page after channel identity and GUID checks. Both streaming clients avoid retaining the complete raw vacancy list in memory.
- Workday still obtains its bounded listing snapshot first, then retrieves and emits validated detail batches of at most 20 postings; detail requests remain limited to the existing concurrency of 3. It no longer creates a task for every posting at once.
- Greenhouse and Workable currently expose a single complete public response rather than page callbacks; the compatibility fallback emits their normalized result as one callback batch. Persistence still splits that batch into configured database transaction chunks. These two adapters are not claimed to stream during the HTTP response.
- The source execution path now persists callback batches immediately in bounded transactions, updates cumulative child-run counters after each commit, and deduplicates vacancy IDs across callback boundaries. Duplicate/invalid IDs make the final inventory partial.
- Optional AI enrichment is queued after each raw batch is committed. The bounded queue allows retrieval to continue while enrichment runs, while limiting pending in-memory batches. Enrichment drains before the source run is finalized.
- Freshness cleanup now runs only after a complete successful/empty inventory; partial, failed and interrupted inventories retain prior records and do not run cleanup/reconciliation.
- Legacy adapter retrieve methods collect streamed batches and return the same ATSAdapterResult shape, preserving existing call sites.
- Career-page crawling remains on its existing whole-result persistence path. Its crawl result and observations need a separate incremental design; no claim of generic crawler streaming is made here.
- No schema migration or concurrency increase is introduced. Per-adapter pagination remains sequential; Workday detail concurrency remains 3.
- Unit coverage has been added for callback ordering, no full-list accumulation in paginated clients, later-page rate-limit partial outcomes, callback persistence failures, cross-batch deduplication and bounded persistence. CI verification is pending.

### Adapter streaming verification — 2 December 2026

- GitHub Actions Architecture Compliance passed on implementation commit `255ddc84d5419cef75d029d4986ce65328773157`; repository formatting also passed.
- Backend suite: **413 passed, 3 skipped, 1 warning**.
- File-line-limit and descriptive naming checks passed.
- Employer-branding regression, TypeScript typecheck and frontend production build passed.
- The first streaming CI run exposed two regressions: Workday duplicate requisition IDs were no longer detected by the refactored detail batches, and a callback-failure test used a legacy adapter that never invoked the callback. Both were corrected; the complete rerun passed.
- The formatting workflow created follow-up commit `f41434a66cba73bbf6b52e7769e93a9eb40adbb9`.
- This verifies mocked adapter and persistence behavior, not live ATS requests or PostgreSQL transaction behavior.
- Remaining scope: generic career-page crawl persistence still waits for the complete crawl result; Greenhouse and Workable remain single-response adapters; live database/ATS smoke tests remain unverified.

## Post-extraction workload boundary — 4 December 2026

This design records the extraction-run implementation and its existing optional enrichment behavior. It must not be interpreted as permission for a future post-extraction worker to reprocess the complete vacancy table after every run.

The dedicated SPECIAL-POST-EXTRACTION-CLEANING milestone owns the target cleaning workflow. It performs a one-time deterministic classification backfill over stored vacancies, then selects only new, changed, unclassified or explicitly retried records. A successful AI cleaning result is reusable only for the same normalized relevant-content fingerprint and prompt/schema version. Extraction IDs and observation timestamps do not invalidate it. If a routine extraction adds two eligible vacancies, only those two should normally enter the new AI cleaning workload; previously cleaned unchanged vacancies are skipped.

Any existing extraction-time optional enrichment must remain bounded to newly persisted/changed content and must not become a full-database scan. Before wiring the post-extraction worker, audit and avoid duplicate AI calls between extraction-time enrichment and the dedicated cleaning task. The required post-extraction output contract (short role description, Requirements, Nice-to-have requirements; no benefits) is distinct from the historical extraction enrichment contract recorded above.
