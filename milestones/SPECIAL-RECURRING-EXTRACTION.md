# Special Milestone — Recurring Vacancy Extraction

**Identifier:** SPECIAL-RECURRING-EXTRACTION  
**Priority:** Immediate — current implementation focus on `dev`  
**Status:** In review — implementation in progress  
**Decision date:** 4 December 2026  
**Scope:** Recurring extraction for companies and sources already registered in Scout

## Purpose

Establish a focused implementation contract for recurring vacancy extraction. The objective is to reuse the working onboarding and extraction foundations wherever appropriate, while avoiding repeated discovery work, unnecessary network requests, long-running operations and timeouts.

This is a dedicated special milestone. It does not replace the repository source of truth or the numbered roadmap. It records the agreed scope, boundaries, implementation approach and acceptance criteria for this work.

## Operating model

Scout has three distinct workflow responsibilities:

1. **Onboarding and initial extraction** — registers a company and its source, resolves the source configuration and platform/adapter, and performs the initial extraction. This workflow is already working and is explicitly out of scope for this milestone.
2. **Recurring extraction** — revisits companies and sources that are already registered and configured. This is the only workflow being implemented in this milestone.
3. **Post-extraction** — a separate responsibility for classifying the stored vacancy population, queueing records for cleanup, and cleaning eligible new or changed content. It is not part of recurring extraction and may run after initial or recurring extraction.

These responsibilities must remain distinct. Do not restructure or replace onboarding as a shortcut for implementing recurring extraction.

## Scope and boundaries

### In scope

- Start from the existing set of registered companies and their registered sources.
- Load each source's persisted configuration and known adapter identity.
- Reuse existing source lookup, adapter factories, adapter retrieval, adapter contracts, normalisation, freshness policy, deduplication and progress/reporting components where they are suitable.
- Retrieve vacancies through the already configured source and adapter.
- Validate the minimum fields required for safe persistence.
- Apply the agreed 35-day admission policy.
- Insert eligible vacancies that do not already exist for the same source/job identity.
- Record honest source/run outcomes, completeness, progress and sanitised failure details.
- Bound concurrency, request timeouts, retries, pagination and batch sizes to keep work predictable and prevent one slow source from holding the entire run indefinitely.

### Explicitly out of scope

- Changes to employer onboarding or initial extraction behaviour.
- Repeating URL discovery, platform detection, source registration or adapter identification for a source whose configuration is already known.
- Replacing existing adapters, crawlers or the shared extraction contract.
- Updating existing vacancy content or observation metadata during recurring extraction.
- AI enrichment, description rewriting, classification, quality scoring, exception review or publishing.
- Automatic lifecycle reconciliation, expiry, archival or deletion during recurring extraction.
- Activating a time-based scheduler or adding hosting/infrastructure.
- Broad repository restructuring, unrelated refactoring or speculative abstractions.

Generic career-page sources may require a different retrieval path from configured ATS sources. Do not silently treat them as configured ATS sources or change their onboarding/discovery behaviour in this milestone. Inspect and document any necessary limitation before changing that path.

## Reuse-first implementation approach

Recurring extraction should be a lightweight execution path over known configuration, not a second onboarding process.

1. Load the registered source and its saved configuration.
2. Select the adapter using the persisted adapter identity and existing adapter factory.
3. Call the existing adapter retrieval implementation using the saved configuration.
4. Reuse the adapter's established normalisation and common extraction contracts.
5. Validate the stable source-scoped external job identity and the fields required by the Scout schema.
6. Apply freshness admission before persistence.
7. Insert only identities not already present.
8. Persist in bounded batches and update source/run progress as work completes.
9. Finalise the extraction outcome without running vacancy lifecycle operations.

Prefer existing tested functions over new implementations. If an existing function combines retrieval with onboarding discovery, upsert mutation, enrichment or lifecycle work, do not call it blindly. Extract or introduce only the smallest seam needed to reuse the safe part. Preserve adapter contracts and avoid broad refactors.

Known configured ATS sources should not be crawled or platform-detected again on every recurring run. A source-specific retrieval failure must be reported as a failure/partial result, not disguised as a successful empty extraction.

## Handoff to post-extraction

Recurring extraction ends when its own retrieval, admission, persistence and run-reporting work is complete. It does not invoke AI cleaning or take ownership of the stored-vacancy cleanup queue.

Its persisted output is the input population for the separate post-extraction workflow:

- Newly inserted vacancy rows are available for deterministic post-extraction classification.
- Existing source/job identities are skipped without updating their stored content. This milestone therefore does not capture changed content for an existing identity.
- The post-extraction workflow may also process previously stored vacancies through its one-time backfill and later incremental sweeps.
- A post-extraction failure does not alter the extraction run outcome or remove successfully persisted vacancies.
- Post-extraction must not infer that an existing vacancy disappeared because it was not returned by the current extraction response.

Changed-content cleaning is supported only when changed normalized content has been persisted through a separately authorized path. Do not silently add update/version behavior to recurring extraction to make that possible.

The exact automatic trigger/orchestration between recurring extraction and post-extraction is not implemented or approved by this milestone. Keep the workflows separate; do not imply that the recurring scheduler also schedules cleaning.

## Freshness admission policy

- A vacancy dated exactly 35 days before the extraction reference time is eligible.
- A vacancy older than 35 days is not admitted as a new vacancy.
- Evaluate a valid `published_at` value first. If it is within the inclusive 35-day window, it determines freshness; do not replace a recent publication date with an update timestamp.
- If `published_at` is older than 35 days, inspect a valid `source_updated_at`. Use the update date only when it is within the inclusive 35-day window. If the update is also old or missing, the vacancy remains stale and the publication date remains the effective displayed date.
- If `published_at` is missing or unusable, use a valid `source_updated_at` as the fallback.

Decision examples (35-day window):

| Publication date | Update date        | Admission result              |
| ---------------- | ------------------ | ----------------------------- |
| Recent           | Missing or old     | Admit using publication date  |
| Old              | Recent             | Admit using update date       |
| Old              | Missing or old     | Exclude as stale              |
| Missing          | Recent             | Admit using update date       |
| Missing          | Missing or invalid | Admit as unknown/unclassified |

- If neither date is usable, admit the vacancy and record its date as unknown/unclassified. Some sources expose only a publication date; that date remains usable without an update field.
- This is an admission rule for vacancies returned by the current extraction only. It is not a retention, cleanup or deletion rule for records already stored in Scout.
- Existing vacancies are not re-admitted or rejected by this check when an extraction encounters the same identity; recurring extraction skips the existing identity without changing it.
- Post-extraction applies its own 35-day cleanup classification to the stored vacancy population, including records created before the current extraction and records not returned by the current source response. That classification is a cleanup-queue decision, not an extraction action.

### Geographic admission

All new vacancies must pass the strict geographic resolver decision dated 5 December 2026 before persistence:

- A unique recognised South African populated-place match qualifies, even if the source provides only the town/city name.
- Country-only and province-only values do not qualify.
- All explicitly remote vacancies are excluded, including remote roles tied to a South African city and listings that combine an office location with a remote option. Any remote component excludes the entire vacancy.
- Verified international, missing, unknown and ambiguous locations are not admitted. Preserve the raw location and resolution evidence; do not guess.
- Resolve multi-location entries independently. A verified South African populated place may qualify the vacancy while all other supplied locations remain represented accurately.
- Use the shared backend resolver and reference data. Do not implement adapter-specific interpretations of South African eligibility.

This pre-persistence gate applies to new recurring-extraction records. The post-extraction milestone may apply the same rule to legacy vacancies already stored before the shared gate was enforced; it must not introduce a broader geographic rule.

## Identity, duplicates and existing vacancies

- Vacancy identity is scoped by registered source and the source's external job ID.
- The database uniqueness constraint on `(source_id, external_job_id)` is the final duplicate protection.
- Do not load the full vacancy table into memory to deduplicate an extraction.
- If an identity already exists, recurring extraction skips it. It must not update its description, title, URLs, fingerprint, timestamps, status or other stored fields.
- Changed content for an existing identity is not overwritten or versioned by this milestone. Handling changed observations belongs to a separately designed future workflow.
- Count inserted and already-existing/skipped records distinctly where the current progress contract permits. Do not report skipped duplicates as newly inserted vacancies.

## Vacancy deletion policy

- Scout has no archived vacancy state or vacancy archive/restore workflow.
- A vacancy deletion in Scout is a permanent deletion from Scout's own database, not a soft delete or an archive flag.
- Deleted vacancies are not retained as archived Scout vacancy records and cannot be restored through an archive/restore action.
- Vacancy deletion is strictly scoped to Scout. It must not initiate deletion or mutation in any other application's database.
- This policy does not authorize recurring extraction to delete existing vacancies. Recurring extraction is insertion-only.
- Do not implement a schema migration, bulk deletion or destructive data operation as part of documenting or implementing recurring extraction without a separately reviewed deletion checkpoint.

## Failure and completeness safety

- A failed, partial, interrupted, paused or cancelled extraction must never cause existing vacancies to be deleted or otherwise changed.
- A successful empty result is not interchangeable with a retrieval failure.
- Incomplete pagination, request errors, rate limits and timeouts must be represented honestly in source/run outcomes.
- A source failure must not prevent independent sources from completing where the existing batch coordinator supports isolation.
- Progress totals must not be fabricated when the adapter cannot establish them.
- Retries must be bounded and must not duplicate committed inserts.

## Known implementation risks to inspect

The previous code investigation identified the following issues. Re-check them against the current `dev` code before implementation; they are investigation findings, not runtime verification:

1. The current vacancy upsert path updates existing records on identity conflict and therefore does not meet the insertion-only requirement.
2. The extraction-run finish path performs `possibly_expired` reconciliation and therefore must not be used unchanged by recurring extraction.
3. Verified: the vacancy INSERT column list includes `source_url`, but its VALUES list omits the `%(source_url)s` parameter even though the mapper supplies it and migration 0002 defines the column as NOT NULL. Correct this focused SQL mismatch.
4. Verified: the generic career-page stager imports `extraction_source_eligibility`, which is absent from the current dev tree. Document only; do not broaden this milestone into onboarding/crawler repair.
5. Verified: batch progress counts non-complete delegated generic-page runs as failed. Review in REC-05/REC-06; do not change generic-page behavior in REC-02.
6. A legacy chunk-persistence module appeared unused and incompatible with the current upsert signature; do not reuse it without a complete reference and contract audit.

## REC-01 audit findings (4 December 2026)

**Audited remote baseline:** `dev` at `f3510fef6a0f1fde98c81e1763a6274fbb0207fa`. The remote repository was inspected; local uncommitted working-tree changes are not visible through the GitHub connection.

### Verified configured-ATS execution flow

1. `ExtractionBatchWorker._extract` invokes `SourceExtractionService.extract_source(source_id, batch_id)`.
2. `execute_source_extraction` loads the registered source through `EmployerSourceRepository` and `get_source_for_extraction`.
3. It selects the adapter factory using the persisted `adapter_key`, passes the stored `adapter_config` to `retrieve_adapter_stream`, and streams normalized vacancies to `VacancyChunkWriter`.
4. The onboarding endpoint `POST /sources/{source_id}/extract` invokes the same service without a batch ID. The existing frontend onboarding import uses that endpoint. This provides a clear boundary for adding recurring-only persistence behavior later without changing the direct onboarding path.

### Verified persistence and policy findings

- `VacancyChunkWriter` currently calls `VacancyRepository.upsert_batch`.
- `VacancyIngestionOperations.upsert_batch` updates existing content and metadata on conflict; when the conflict produces no returned row, it also executes a follow-up UPDATE. It is not safe for recurring insertion-only use.
- The INSERT column list includes `source_url`, but the VALUES list omits `%(source_url)s`. The mapper already supplies the value, and migration `0002-create-vacancies-and-extraction-runs.sql` defines `vacancies.source_url` as NOT NULL. This is a verified static SQL mismatch; no database operation was run.
- Migration 0002 enforces UNIQUE `(source_id, external_job_id)`, which is the required final duplicate guard.
- The approved freshness policy evaluates `published_at` first, consults `source_updated_at` only when publication is older than 35 days (or missing/invalid), admits unknown dates, and uses an inclusive 35-day boundary. The implementation and tests must match the 4 December 2026 source-of-truth decision.
- `ExtractionRunFinishOperations.finish` performs `possibly_expired` reconciliation after a complete successful run. This remains a REC-05 blocker and is not changed in REC-02.

### Generic career-page boundary and limitations

- Registered `career_page` sources take a separate crawler/staging path; they are not treated as configured ATS sources.
- The current career-page stager imports `scout.vacancy_ingestion.extraction_source_eligibility`, but that module is absent from the inspected `dev` tree. This is a verified repository inconsistency. It is documented only; this checkpoint does not repair or alter career-page onboarding/crawling.
- The delegated registered-source path records a successful but incomplete run. Batch progress currently counts any non-complete, non-running outcome as failed. This progress mismatch is verified statically and remains for REC-05/REC-06 review.
- The legacy `source_extraction_chunk_persistence.py` path performs upsert, enrichment and deletion; it is not used by the active `SourceExtractionService` call path inspected here and will not be reused.

### REC-01 outcome

The configured ATS retrieval and onboarding boundaries are identified. The smallest REC-02 change is to add a separate insertion-only repository operation, preserve the existing upsert method for the direct onboarding path, correct the shared INSERT parameter mismatch, and add focused persistence tests. No tests, builds, migrations or database operations were run.

## Implementation checkpoints

### REC-01 — Current-state audit

**Status:** Audit completed; findings recorded above.

- Verify the remote `dev` execution path, source lookup, adapter selection, retrieval, normalization, persistence and finalization.
- Identify safe onboarding reuse and operations that recurring extraction must bypass.
- Record verified schema/persistence defects and generic career-page limitations.
- Produce the smallest file-level plan before code changes.

**Acceptance:** Verified execution flow and file-level implementation plan; no code changes in this checkpoint.

### REC-02 — Persistence correction

**Status:** Implemented; verification pending.

- Add a separate insertion-only persistence operation using `(source_id, external_job_id)`.
- Preserve the database uniqueness constraint and use `ON CONFLICT DO NOTHING`; never update an existing vacancy.
- Correct the verified `source_url` INSERT parameter mismatch.
- Keep the existing upsert operation available for the direct onboarding/initial-extraction path.
- Add focused tests for insert, duplicate conflict and source URL parameter mapping.

**Acceptance:** Repeated insertion attempts cannot mutate an existing vacancy; inserts include the required source URL; focused tests are added. Execution of tests remains subject to authorization.

### REC-03 — Freshness and duplicate handling

**Status:** Implemented; focused tests expanded on 4 December 2026; verification pending.

- Verify and test the existing 35-day admission policy.
- Prefer a recent `published_at`; consult `source_updated_at` only when publication is old or unavailable.
- Admit exactly 35 days old; reject older dates unless a valid recent update rescues an old publication.
- Admit and classify unknown dates.
- Skip existing source/job identities and distinguish inserted from skipped records.
- Added explicit insertion result counts for inserted, skipped-existing, freshness-excluded and unknown-date inserts.

**Implementation evidence:** The policy evaluates publication date first, uses a recent publication date unchanged, and consults the source update date only when publication is old or unavailable. Sources without an update field continue to use their publication date. The insert-only operation counts database conflicts as skipped-existing and never updates them. Unknown dates are counted only for newly inserted records. Focused tests cover the inclusive boundary, recent publication with an older update, old publication with a recent update, old publication without an update, missing/invalid dates, unknown dates and UTC normalization. No schema change was required.

**Verification:** Tests and repository quality checks have not been run. The prior source-update-first implementation and test expectation were superseded by the 4 December 2026 conditional rule.

**Acceptance:** Freshness boundaries, fallback dates, unknown dates and duplicate handling behave exactly as specified.

### REC-04 — Recurring execution path

**Status:** Implemented; verification pending.

- The batch execution path now selects insertion-only persistence for configured ATS sources when a batch ID is present.
- The existing persisted source lookup, adapter factory, adapter configuration, retrieval stream and normalisation contract remain unchanged.
- Direct onboarding extraction has no batch ID and continues to use the existing upsert writer.
- Persistence remains chunked using the existing configured chunk size.
- Recurring writer accounting distinguishes inserted and skipped-existing records internally; the existing run progress contract records skipped-existing rows under unchanged because it has no dedicated skipped counter.
- Freshness-excluded and unknown-date counts are retained by the writer. The existing run schema does not currently persist unknown-date counts separately.
- Added a focused writer test proving recurring mode calls insert_new_batch and never calls upsert_batch.
- Generic career-page extraction remains untouched and is not yet safe for recurring execution; it still follows its separate crawl/staging path. This limitation is documented rather than changing onboarding/crawling behavior.

**Important remaining safety gap:** Run finalisation still invokes the existing possibly_expired reconciliation for complete successful runs. REC-05 must separate recurring finalisation from lifecycle reconciliation before the complete recurring workflow can be considered safe. This checkpoint only connects insertion-only persistence and does not claim that finalisation is safe.

**Verification:** Tests and repository quality checks have not been run.

### REC-05 — Run finalisation and progress

**Status:** Implemented; verification pending.

- Extraction-run finalisation now accepts an explicit `reconcile_missing` policy, defaulting to the existing behavior for non-recurring extraction.
- Recurring ATS runs pass `reconcile_missing=False`; successful recurring runs therefore do not execute the `UPDATE vacancies ... status = 'possibly_expired'` reconciliation.
- Existing onboarding/direct extraction retains the default reconciliation behavior.
- Run outcome, completeness, baseline, inserted, unchanged and freshness-excluded counters continue to be finalised through the existing run contract.
- Recurring skipped-existing records are counted separately in the writer, then included in the existing `jobs_unchanged` field because no dedicated database/API field exists. Unknown-date insert counts remain writer-local for the same reason.
- Batch aggregation continues to derive successful/failed source counts and vacancy totals from each source's latest run. No batch schema change was introduced.
- Added a focused repository test asserting recurring finalisation records zero missing vacancies and does not issue the vacancy lifecycle UPDATE. Existing non-recurring reconciliation behavior remains covered.

**Verification:** Tests and repository quality checks have not been run.

**Acceptance limitation:** The configured ATS recurring path is protected from lifecycle reconciliation. Generic career-page recurring extraction remains outside this implementation and must not be treated as supported.

### REC-06 — Failure handling and performance

**Status:** Implemented; failure-injection tests added on 4 December 2026; verification pending.

- Added a configurable per-source ATS request timeout (60 seconds by default, bounded to 5–300 seconds).
- Added bounded recurring-only retries for transient and rate-limited adapter outcomes (one retry by default, maximum two) with a bounded linear backoff.
- Retries create a fresh adapter instance. Previously committed chunks remain safe because recurring persistence is insertion-only and duplicate identities are ignored.
- Preserved the existing global source concurrency, per-adapter concurrency and persistence chunk-size limits. Pagination remains governed by each existing adapter's pagination implementation; no new global page cap was introduced.
- Independent source exceptions remain isolated by the batch worker.
- A batch cancel request now stops scheduling pending sources and cancels active source tasks rather than waiting indefinitely for all active retrievals to return.
- Cancelled ATS source tasks finalise their run as incomplete with a sanitised cancellation detail; committed inserts remain committed and existing vacancies are not mutated.
- Adapter cleanup is attempted on cancellation with a five-second bound.
- Direct onboarding extraction does not use the recurring timeout/retry wrapper and retains its existing behavior.
- Added focused tests for transient retry, rate-limit retry bounds, timeout retry, timeout exhaustion and fresh adapter instances. Added a retry-replay test proving already committed vacancy IDs are not written again when an adapter attempt is replayed. Existing scheduler coverage exercises stopping active tasks after a cancellation request. Tests have not been executed.

**Verification:** Tests, builds and quality checks have not been run. No live source requests or database operations were performed.

**Acceptance limitation:** Cancellation is cooperative at the async task/network boundary. A synchronous or non-cooperative adapter operation cannot be guaranteed to stop immediately. Generic career-page extraction remains outside the safe recurring ATS path. Adapter-level pagination bounds have not been independently verified in this checkpoint.

### REC-06 diagnostics — next-run failure evidence

**Status:** Instrumentation implemented on 4 December 2026; verification and live extraction pending.

Recurring ATS extraction now records structured per-source diagnostics in `extraction_runs.diagnostics`:

- Adapter outcome, completeness, pages fetched and provider-reported total when available.
- Retry attempts, retry outcomes, timeout count and configured request timeout.
- Normalized vacancy count; missing publication/update/both dates; missing and short descriptions; average description length.
- Whether raw payloads contain recognizable requirements/qualification or responsibilities/duties keys.
- Inserted, skipped-existing, freshness-excluded, unknown-date and duplicate/invalid-ID counts.

Diagnostics record field presence and measurable content signals only. They do not claim to determine whether a description is genuinely job-specific or whether its requirements are complete. No vacancy admission, mapping, persistence, onboarding or post-extraction behavior is changed by this instrumentation.

**Database prerequisite:** Apply migration `0029-add-extraction-run-diagnostics.sql` to the Scout Supabase database before running recurring extraction with this code. The migration adds a non-null JSONB diagnostics column to `extraction_runs`; no existing vacancy rows are modified.

**Verification:** Focused tests were added for quality counters and retry/timeout reporting. Test execution, repository quality checks and the next live recurring extraction remain pending. Do not claim extraction reliability is fixed until the resulting per-source evidence has been reviewed.

### REC-07 — Regression testing and acceptance

**Status:** Outstanding; focused regression coverage has been added. Automatic repository formatting passed on 10 December 2026. Architecture Compliance stopped at the file-line-limit gate; the test suites and frontend checks were skipped.

- Added `backend/test-suites/unit-tests/test_extraction_batch_source_diagnostics.py` to cover source diagnostics exposure, terminal-state mapping, successful-empty versus partial outcomes and source-progress query parameters.
- The changed source-progress component was split to remain within the 100-line limit.
- The remaining five pre-existing line-limit violations are `extraction_batch_worker.py` (134), `extraction_batch_service.py` (126), `test_extraction_run_repository_deltas.py` (114), `ExtractionBatchReportHistory.tsx` (110) and `test_extraction_batch_read_operations.py` (102). These protected files were not changed.
- The backend test suite, frontend regression tests, TypeScript check and frontend build did not run because the architecture workflow stopped at the line-limit gate.
- Test insertion-only persistence and duplicate conflicts.
- Test freshness boundaries, unknown dates and changed content for existing identities.
- Inject transient failures, rate limits, timeouts and retry exhaustion; verify bounded attempts and honest final outcomes.
- Verify partial chunk commits remain safe when a later attempt fails or retries.
- Test successful empty, partial, failed and interrupted runs.
- Test finalisation and source-level progress.
- Verify onboarding and initial extraction remain unchanged.
- Run required repository quality gates and record exact commands/results.
- Review the complete Git diff for scope creep.

**Acceptance:** Agreed behaviors are verified, limitations are documented, and the milestone remains In review until explicit user acceptance.

### REC-08 checkpoint — separate current extraction from report history

**Status:** Backend correction implemented on 4 December 2026; automated verification pending.

- The current-extraction lookup now returns only active/resumable batch states: queued, running, pause requested, paused and cancel requested.
- Terminal batches (succeeded, partial, failed, cancelled and interrupted) remain in the extraction-batch table and Reports history, but are no longer restored into the live Extraction view after navigation or backend restart.
- Starting a new batch checks the current active batch and attempts stale-worker recovery before creating another batch. A genuinely active or paused batch remains protected by the existing one-active-batch database constraint.
- No extraction history is deleted and no database migration is required for this correction.

This separates live operational state from historical reporting. It does not yet complete the broader REC-08 live monitoring UI acceptance criteria.

### REC-08 — Live extraction monitoring UI

**Status:** Implementation in progress on `dev`; source-level diagnostics and terminal-state visibility wired through the API/UI on 10 December 2026. Verification pending.

- The live Extraction view reuses the existing batch controls and polling workflow; onboarding and initial extraction remain unchanged.
- Source progress now exposes the active source's current batch stage, persisted adapter/persistence diagnostics, source timestamps and terminal cancellation/interruption outcomes.
- The UI displays page/provider totals, attempt/retry/timeout counts, inserted/existing-skipped/freshness-excluded/location-excluded/undated counters where diagnostics are available.
- Transient and rate-limited source failures are identified as retryable on a subsequent run. Other source outcomes remain visible by their actual outcome category and diagnostic detail.
- The batch summary displays received, inserted, existing-skipped and freshness-excluded totals. Source filters include cancelled and interrupted outcomes.
- Pending sources in a cancelled or interrupted batch are no longer misleadingly shown as waiting. Successful empty results are distinct from partial retrieval and count as successful sources in the UI.
- Existing batch polling, pause/resume/cancel actions and separate report history remain in place.

**Remaining work:**

- Verify the live screen against a real application run, including cancellation transitioning to a terminal state; no runtime verification is claimed yet.
- Confirm migration `0029-add-extraction-run-diagnostics.sql` is applied to the Scout database before using the diagnostics-backed query.
- Review the existing batch-level stage and source outcome presentation during the live run, then correct any application issues found.

**Acceptance:** An operator can tell what the worker is doing now, which sources are waiting/running/finished/failed, why a source failed, and whether cancellation has completed. The screen must not present stale or historical counts as live progress.

## Working constraints

- Work on `dev` only.
- Preserve existing user changes, onboarding behaviour, adapters, registries, migrations and historical evidence.
- Keep changes small and cohesive. Handwritten source files must remain within the repository's 100-physical-line limit.
- Do not run tests, builds, lint, migrations or database operations unless the user authorizes them for the relevant checkpoint.
- Do not deploy, provision infrastructure, introduce paid services or activate scheduling.
- Do not perform destructive data operations as part of recurring extraction.
- Do not mark this milestone Accepted; acceptance belongs to the user.

## Acceptance criteria

- Onboarding and initial extraction behaviour remain unchanged.
- Recurring extraction uses saved source configuration and known adapter identity for configured ATS sources.
- Known ATS sources do not repeat onboarding discovery or platform detection on every run.
- Existing adapter retrieval and normalisation contracts are reused wherever safe.
- Eligible new vacancies are inserted in bounded batches.
- Existing vacancy identities are skipped without any field or metadata mutation.
- The 35-day freshness policy is applied exactly, including the inclusive boundary and admission of unknown dates.
- Duplicate protection remains database-enforced and source-scoped.
- Recurring extraction does not enrich, classify, review, publish, reconcile lifecycle, archive or delete existing vacancies.
- Failed, partial, interrupted, paused or cancelled runs do not mutate existing vacancies.
- Source/run progress and outcomes distinguish successful empty results from failures and partial retrieval.
- Request timeouts, retries, concurrency and batch sizes are bounded.
- Vacancy deletion semantics in Scout are permanent deletion, with no archive/restore vacancy workflow.
- Relevant focused tests and mandatory repository checks pass with recorded evidence.
- The milestone remains In review until explicit user acceptance.

## Decision record — recurring extraction scope and permanent vacancy deletion (4 December 2026)

The user confirmed that the immediate focus is recurring extraction only. Onboarding/initial extraction is working and must remain untouched. Recurring extraction must reuse existing onboarding-established source configuration, adapter selection, retrieval and normalisation capabilities wherever safe, rather than repeating discovery work or building a second pipeline.

The user also decided that vacancies in Scout are permanently deleted rather than archived. This deletion rule is local to Scout's own database. It does not create cross-application deletion behavior. The permanent-deletion decision does not make recurring extraction responsible for deleting existing vacancies; recurring extraction remains insertion-only.

### REC-09 — South African geographic verification and admission gate

**Status:** In progress; implementation and focused verification are on `dev`. The full backend suite has run but is not green because of one pre-existing extraction-batch read assertion and five protected line-limit violations. Production reference-data import, storage measurement and existing-data impact analysis remain outstanding. Do not mark accepted or complete until the remaining evidence is recorded and the user approves.

**Purpose:** Prevent vacancies without reliable South African work-location evidence from becoming eligible, while retaining all fresh incoming vacancies and their geography outcomes for auditability.

**Authoritative decisions**

- A recognised South African populated place is sufficient evidence, regardless of population. The employer does not need to include province or country.
- Country-only (`South Africa`, `ZA`, `ZAF`) and province-only values are insufficient.
- All explicitly remote vacancies are excluded, regardless of whether a South African city is also mentioned. Any remote component excludes the entire vacancy. Verified international locations are rejected.
- Missing, unknown and ambiguous locations do not qualify as active vacancies.
- There is no human approval, pending state or manual review queue. Extraction continues automatically; every fresh incoming vacancy is persisted with its geography decision. Only a verified South African populated place is stored as `active`; all other geography outcomes are stored as `excluded_location` with structured evidence.
- For multiple locations, resolve each component independently and preserve all evidence. Any explicit remote component excludes the entire vacancy, even when another component identifies a recognised South African office location. A remote component must never be overridden by a resolved city.
- Do not infer vacancy location from employer headquarters, employer address, company country or incidental job-description text.
- Preserve the employer-provided location and the evidence/outcome used by the resolver.

**Reference dataset and storage**

- Use the GeoNames South Africa country extract (`ZA.zip`) as the initial reference dataset; do not download or store the worldwide dataset.
- Filter relevant populated-place feature-class-P records without population thresholds. The current implementation includes PPL, PPLA, PPLA2, PPLA3, PPLC, PPLF, PPLL and PPLX.
- Prepare alternate names offline from `alternateNamesV2`; retain English and language-neutral aliases while excluding entries marked colloquial or historical. Exact alias collisions remain ambiguous.
- Import a compact, versioned reference dataset into Scout PostgreSQL. The importer is upsert-only and records source version and checksum. Measure the actual database footprint before any production import.
- GeoNames data is available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); credit [GeoNames](https://www.geonames.org/) with a link/reference and treat the data as provided without warranty. The bundled ISO country-name/code reference is generated from pycountry 24.6.1 data; its provenance and LGPL-2.1-only source license are recorded in the data file. Neither requires a new runtime dependency.
- Do not add live geocoding calls or a new runtime dependency.

**Resolution and admission flow**

1. Every active ATS and career-page persistence path uses the shared backend resolver before vacancy persistence.
2. Exact canonical names and exact eligible aliases are resolved against the local South African registry.
3. Unique matches qualify regardless of population. Name collisions remain ambiguous unless an explicit province disambiguates them.
4. Any explicit remote designation takes precedence over all city, province or country matches and excludes the vacancy.
5. Country-only, country-code-only, province-only, missing, unknown, ambiguous and verified international values do not qualify.
6. Fuzzy matching never auto-resolves.
7. Persist every fresh incoming vacancy with `active` or `excluded_location`, its overall resolution status, resolved GeoNames IDs and per-component evidence. Maintain the separate exclusion-evidence table for currently excluded records; clear that row when a subsequent upsert resolves the vacancy.
8. The incoming 35-day freshness admission rule remains separate from post-extraction classification of the stored population. A valid `published_at` date is authoritative; `source_updated_at` is used only when the publication date is missing or invalid. The 35-day boundary is inclusive, and vacancies with no usable dates are admitted but diagnosed as undated.

**Integration boundaries**

- Geography is a shared ingestion eligibility rule, not an AI-cleaning or post-extraction responsibility.
- Recurring extraction handles source retrieval, incoming freshness admission, geography classification and persistence only.
- Post-extraction owns stored-population duplicate/freshness classification, cleanup categories, AI cleaning/retries, bulk deletion and related identity tombstones. Do not add those operations to extraction.
- No existing vacancy rows may be bulk-mutated or deleted under REC-09. Existing-record analysis is read-only and requires a separate report.

**Current implementation evidence on `dev`**

- Migrations 0030–0034 define geographic references, vacancy resolution evidence, excluded-location evidence, the `excluded_location` status and idempotent alias identity.
- The deterministic resolver supports independently evaluated multi-location components, exact canonical/alias matching, province disambiguation, remote/international outcomes and structured evidence. International names and unambiguous alpha-3 country codes use a bundled offline ISO reference; ambiguous two-letter region codes are not treated as verified countries.
- The shared persistence gate is integrated into upsert and insert-only vacancy persistence, including career-page persistence through the repository.
- Non-eligible fresh vacancies are retained as `excluded_location`; they are not dropped or held for manual approval.
- Regression tests cover resolver decisions, international country names/codes, persistence, multi-location outcomes, alias imports and exclusion cleanup. The dedicated REC-09 workflow applies all 33 migrations to a disposable PostgreSQL 16 database and verifies the `excluded_location` constraint plus idempotent neutral-language alias upserts; this check passed.
- The latest focused REC-09 regression suite passed: **45 passed**. All 33 migrations and neutral-language alias upsert idempotency passed against disposable PostgreSQL 16. Repository formatting passed. The full backend suite reported **507 passed, 3 skipped, 2 failed**: one pre-existing extraction-batch read assertion and the repository line-limit guard for five protected files. Those files remain untouched.
- No migrations or reference-data imports have been run against production.

**Remaining work**

1. Obtain the exact GeoNames `ZA.zip` and `alternateNamesV2.zip` source files in the execution environment; record their checksums, selected-row coverage and collision counts. The repository's 203-row location-classification review CSV is not a substitute for the source dataset. The GeoNames CC BY 4.0 attribution requirement is documented.
2. Import the filtered reference data into a disposable PostgreSQL database and measure actual table/index footprint. The migration sequence and alias upsert behavior are already verified on an empty PostgreSQL 16 database; no production import is authorized yet.
3. Review the two full-suite failures without changing the five protected files. The latest full backend result is 507 passed, 3 skipped and 2 failed; the focused REC-09 suite passes 45 tests.
4. Run `backend/scripts/report-geographic-vacancy-impact.py` after the approved reference dataset is loaded, using read-only database access. The report groups existing vacancies by current status and geography decision and includes geographic table/index sizes. It has not been run because production database access and imported reference data are not available here. Do not mutate or delete existing vacancies.
5. Record the data checksum, storage measurement, full test evidence and impact report. REC-09 remains in progress until the user reviews and accepts it.

## Location search proximity policy (decision: 8 December 2026)

- Vacancy eligibility and location search are separate concerns. The South African populated-place gate determines whether a vacancy may be ingested; proximity search only determines which already-eligible vacancies are returned for a location query.
- A location search uses the selected recognised place as its centre and a configurable proximity radius. The agreed default radius is **100 kilometres**.
- The 100 km radius is a search default, not a hardcoded eligibility rule. Keep it configurable so the product can change the default or allow a narrower/wider selection without changing ingestion rules.
- Include vacancies whose resolved place coordinates fall within the selected centre's radius. Do not include a separate place merely because it is commonly associated with the same metro or region.
- Preserve and display each vacancy's actual resolved place. A vacancy in Stellenbosch or Durbanville must not be relabelled as Cape Town; where included by distance, it remains identified by its own location.
- Use the locally stored geographic coordinates from the South African reference data. Do not add per-search or per-vacancy calls to the GeoNames service.
- This search policy does not relax the location eligibility rules, infer missing locations, or change the shared pre-persistence gate.

### REC-09 implementation checkpoints — execution plan

The implementation is underway on `dev`. Checkpoint evidence is tracked below; no checkpoint is accepted solely because code has been committed.

| Checkpoint                                     | Current state                                                                   | Remaining evidence                                                                                         |
| ---------------------------------------------- | ------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| REC-09-C01 — repository and dataset audit      | Persistence paths and licensing reviewed                                        | Source-file checksums, coverage/collision record and dataset file inspection remain                        |
| REC-09-C02 — reference-data design and import  | Schema/importer implemented; migrations verified on disposable PostgreSQL 16    | Import actual GeoNames files and measure table/index footprint; no production import                       |
| REC-09-C03 — deterministic resolver            | Implemented; focused tests passed                                               | Full backend regression run and final review                                                               |
| REC-09-C04 — shared pre-persistence gate       | Integrated and audited                                                          | Confirm diagnostics in the full backend run; location and freshness exclusions are separately recorded     |
| REC-09-C05 — tests and regression verification | 45 focused tests passed; all 33 migrations verified on disposable PostgreSQL 16 | Full backend suite: 507 passed, 3 skipped, 2 failed; five protected line-limit violations remain untouched |
| REC-09-C06 — existing-data impact report       | Not started                                                                     | Requires the imported reference dataset and read-only production database access; no row changes permitted |

**Cross-checkpoint constraints**

- No human approval, pending status or manual review queue. Fresh incoming vacancies are persisted with a deterministic geography result; only verified South African locations are active.
- The 100 km configurable proximity-search default is separate from ingestion eligibility.
- Keep resolution deterministic and offline. Do not add paid services, live geocoding or a worldwide gazetteer.
- Do not apply migrations or import reference data into production until disposable-database verification and storage measurement are complete.
- The five existing architecture line-limit violations are outside this REC-09 change. Do not refactor those files merely to make this workflow proceed.
- Extraction does not run post-extraction duplicate/freshness classification, AI cleaning, cleanup queues, retries, bulk deletion or identity-tombstone management.
- The existing vacancy population remains read-only throughout REC-09. C06 is an impact report, not a cleanup operation.

## Operating schedule and hosting boundary

The current recurring-extraction workflow is manually initiated by the existing admin button. Automated scheduling is deferred until the application is hosted and a scheduler/worker has been implemented, tested and explicitly accepted.

The approved target is two starts per day, 12 hours apart: 06:00 and 18:00 in `Africa/Johannesburg`. Each run has a maximum duration of one hour, is protected against overlap and exits as soon as its work is complete. The future scheduler must invoke the same recurring-extraction workflow as the manual button. This milestone does not activate scheduling or define an automatic post-extraction trigger.

Onboarding and initial extraction remain unchanged and out of scope.

## Shared extraction core clarification — 10 December 2026

**Decision:** Onboarding/initial extraction and recurring extraction must reuse one extraction core wherever their responsibilities overlap. This supersedes the earlier exclusion of all onboarding extraction changes, but does not merge employer registration/discovery with recurring execution.

### Shared responsibilities

- Use one source extraction entry point and common normalized vacancy contract.
- Share vacancy batch writing, persistence diagnostics and extraction-run finalization across configured ATS and generic career-page retrieval.
- Keep source-specific retrieval strategies separate: configured ATS adapters use their registered adapter; generic career pages use the crawler until a suitable adapter is detected.
- Keep onboarding identity discovery, company confirmation, source registration and source configuration as distinct onboarding responsibilities.
- Keep AI-assisted interpretation behind the normalized extraction contract. AI output remains untrusted and must pass deterministic validation.

### Mode-specific policies that must remain distinct

- Onboarding/initial extraction retains its approved upsert behavior.
- Recurring extraction remains insertion-only, applies the inclusive 35-day admission policy and strict geographic/remote exclusions, and never reconciles missing vacancies.
- A partial or failed run never reconciles missing vacancies in either mode.
- Staging may remain as a recovery boundary for generic career-page crawling, but staged records must be promoted through the same shared writer and finalization policy as ATS adapter records.

### REC-SHARED-01 — Shared writer and run lifecycle

**Status:** Implemented on `dev`; verification pending.

- Added `source_extraction_pipeline.py` as the common writer-construction and run-finalization seam.
- Configured ATS extraction and generic career-page promotion now obtain `VacancyChunkWriter` through the same factory.
- Both paths now use the same finalization function, which applies reconciliation only when the writer is not insertion-only.
- Career-page crawl diagnostics are attached to the extraction run, and caught exceptions retain sanitized error details instead of collapsing to an exception class.
- Added unit coverage for onboarding versus recurring writer policy and reconciliation behavior.

**Not yet delivered by this checkpoint:** AI-assisted page interpretation, richer HTML/JavaScript extraction strategies, company identity resolution, logo discovery improvements, or live-source verification. These require separate bounded checkpoints. No tests, builds, lint checks, database operations or live extractions were run as part of REC-SHARED-01.

### REC-SHARED-02 — Generic career-page extraction strategies

**Status:** Implemented on `dev`; verification pending.

- Added deterministic HTML vacancy-card parsing as a fallback after JSON-LD `JobPosting` extraction.
- Generic HTML extraction requires a same-host HTTPS job-detail URL, uses a nearby card heading for the title, and reads labelled location/description fields where present.
- External ATS links remain on the platform detection and registered-adapter route rather than being ingested as generic HTML vacancies.
- Added opt-in AI interpretation when deterministic extraction returns no vacancies. AI output is constrained to observed same-host job links, exact page evidence, titles and locations found in the source text. Descriptions are retained only when their exact text occurs in the source.
- Added opt-in Playwright rendering when HTTP retrieval finds no vacancies and no known ATS platform is detected. Browser concurrency is one; existing crawler request, depth, timeout, robots and response-size settings remain in force.
- Page diagnostics now retain page title, outcome and extraction detail.

**Configuration:** AI remains disabled unless `AI_ENABLED=true`. Browser rendering remains disabled unless `CRAWLER_BROWSER_FALLBACK_ENABLED=true`. The existing `backend/.env.example` already exposes both controls. Playwright browser binaries must be installed in the local runtime before browser fallback is enabled.

**Verification status:** Unit tests were added/updated for HTML extraction, AI evidence validation, browser fallback routing and the changed HTTP crawler factory. Tests have not been run. Playwright runtime availability and live generic/ATS sources have not been verified. This checkpoint does not claim Shoprite or Takealot extraction is fixed.

**Preserved policies:** Registered ATS adapters retain precedence; onboarding/recurring persistence policies remain distinct; all normalized vacancies still pass through the shared writer and deterministic freshness, geographic, remote and persistence gates.

**Not delivered:** Employer/company-name identity resolution, logo discovery improvements, a broad site-specific selector library, AI extraction for pages with no candidate job links, and live-source acceptance. These remain separate work.
