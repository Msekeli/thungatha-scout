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
- Explicit remote vacancies are excluded, including roles that mention South Africa.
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

**Status:** Not started; deliberately separate from REC-06.

- Replace the confusing operations-dashboard presentation of a running batch with a clear live extraction experience.
- Show overall batch state, elapsed time, source totals and honest progress without inventing percentages when totals are unknown.
- Show each employer/source as queued, running, succeeded, partially completed, failed, cancelled or interrupted, with its current stage and meaningful counters.
- Surface source-specific error category, readable diagnostic, retryability and timestamps.
- Provide clear pause, resume and cancel actions with truthful transition states. A cancel request must visibly progress to a terminal state rather than remaining indefinitely on "Cancelling...".
- Refresh live state automatically and distinguish live batch counts from historical source statistics.
- Preserve the existing onboarding UI and initial extraction flow.
- Reuse the existing batch and source-progress APIs where adequate; add only the smallest backend/API progress contract changes required for useful live detail.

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

**Status:** Planned; decision agreed 5 December 2026. Implementation and verification have not started.

**Purpose:** Prevent vacancies without reliable South African work-location evidence from entering Scout, while accepting legitimate South African vacancies when the employer supplies only a town/city name and omits the province or country.

**Authoritative decisions**

- A recognised South African populated place is sufficient evidence. The employer does not need to include its province, country name or country code.
- A country name/code alone (including `South Africa`, `ZA` or `ZAF`) is never sufficient.
- A province name alone is never sufficient.
- Explicit remote vacancies are excluded, including those labelled Remote, Remote - South Africa, Remote - ZA or equivalent. A South African employer or a South Africa mention does not make a remote vacancy eligible.
- A recognised location outside South Africa is rejected.
- Missing, unknown or ambiguous location evidence is not accepted. Preserve it as an unresolved/review outcome where the existing ingestion and diagnostics contracts support that outcome; do not silently guess or persist it as an eligible vacancy.
- Do not infer vacancy location from employer headquarters, employer address, job-description mentions, company country, or unrelated text.
- Preserve the raw employer-supplied location and the evidence used to resolve it.
- For vacancies advertising multiple locations, resolve each location independently. A verified South African location may qualify the vacancy; retain the full location set and do not relabel international locations as South African.

**Reference dataset and storage**

- Use the GeoNames country-specific South Africa extract (`ZA.zip`) as the initial reference source; do not download or store the worldwide dataset.
- Process the extract offline and retain only relevant populated-place records (GeoNames feature class `P`) and the alternative names needed for matching. Exclude unrelated geographic features.
- Inspect actual extract contents and licensing/attribution requirements before import. Do not assume the extract contains complete suburb, municipality or parent-child relationships.
- Import a compact, versioned reference dataset into Scout's existing PostgreSQL database. Record source/version and import date. Do not retain the ZIP or expanded source dump in the production database.
- Keep the dataset deliberately small to protect the Supabase 500 MB database allowance. Measure the filtered row count and actual storage footprint before deciding whether any supplementary South African dataset is necessary.
- Do not add a live external geocoding API dependency or call GeoNames during each vacancy extraction.

**Resolution and admission flow**

1. Each adapter supplies its source location fields to a shared backend location resolver; adapters must not implement independent country-acceptance rules.
2. Normalize the raw location and resolve exact canonical names and verified alternative names against the local South African registry.
3. Accept only a sufficiently reliable match to a populated South African place. A town-only value is valid when uniquely resolved.
4. Explicitly detect and reject remote work designations before treating a country mention or other text as location evidence.
5. Reject country-only, country-code-only, province-only and verified non-South-African locations.
6. Route ambiguous, missing and unrecognised locations to a non-eligible unresolved outcome; never use fuzzy similarity alone to approve a vacancy.
7. Apply the geographic eligibility gate before vacancy persistence. Search/export filtering is not a substitute for ingestion eligibility.

**Matching safeguards**

- Exact normalized names and curated/authoritative aliases are the approval basis.
- Fuzzy matching may generate candidate suggestions for review or controlled alias curation; it must not automatically approve ambiguous matches.
- Resolve collisions where a place name exists in more than one country conservatively. A bare ambiguous name is not verified merely because a South African match exists.
- Preserve the raw location, normalized candidate, geographic identifier, match method and resolution outcome for auditability.
- Do not assume GeoNames alone provides all South African suburbs or locality-to-metro relationships. Identify coverage gaps from real extraction evidence before adding data sources or expanding the schema.

**Integration boundaries**

- The resolver and eligibility policy must be shared by every vacancy-ingestion path (configured ATS adapters and career-page extraction), so an adapter cannot bypass the rule.
- Preserve company registration, source registration, source discovery and adapter retrieval behavior. This checkpoint changes vacancy-location eligibility, not the onboarding workflow.
- The current code investigation found that `VacancyIngestionOperations.upsert_batch()` does not enforce the geography matcher. Reinspect the current `dev` code and all persistence paths before implementation; do not assume one call site covers every path.
- Do not silently change existing vacancy rows or run a bulk deletion as part of this checkpoint. Existing out-of-scope records require a separately reviewed cleanup/backfill plan.

**Acceptance criteria**

- Town/city-only South African locations such as Cape Town, Johannesburg, Stellenbosch, Gqeberha, East London and Mthatha resolve without requiring province/country text, provided the actual registry contains a unique verified record.
- Recognised alternative names (for example, Port Elizabeth for Gqeberha) resolve through explicit dataset aliases.
- Country-only, country-code-only and province-only values are rejected.
- Explicit remote vacancies are rejected even when they mention South Africa.
- Verified international locations are rejected.
- Missing, unknown and ambiguous locations are not admitted and are observable as unresolved/review outcomes.
- Employer headquarters and unrelated description text cannot qualify a vacancy.
- Multi-location vacancies preserve all supplied locations and qualify only on independently verified South African place evidence.
- All ingestion paths apply the same gate before persistence.
- Tests cover exact names, aliases, normalization, ambiguous names, remote labels, country/province-only labels, international locations, missing locations, multiple locations and adapter/persistence bypass attempts.
- Dataset row count and database storage impact are measured and recorded; no unnecessary global dataset or live geocoding service is introduced.
- No existing vacancy is bulk-deleted or mutated by this checkpoint.

**Implementation order**

1. Inspect and measure the GeoNames `ZA.zip` contents, feature-class-P coverage, alternative-name availability and licence/attribution requirements.
2. Build a repeatable offline filtering/import script and measure the resulting PostgreSQL footprint.
3. Define the minimal location-reference schema and deterministic resolver contract.
4. Audit every active ingestion/persistence path and integrate one shared eligibility gate.
5. Add focused unit, adapter-contract and persistence tests.
6. Review existing stored vacancies separately and propose any cleanup only after reporting counts and obtaining explicit approval.
7. Update source-of-truth and technical documentation with actual implementation evidence; do not mark REC-09 complete until checks have run.

## Location search proximity policy (decision: 8 December 2026)

- Vacancy eligibility and location search are separate concerns. The South African populated-place gate determines whether a vacancy may be ingested; proximity search only determines which already-eligible vacancies are returned for a location query.
- A location search uses the selected recognised place as its centre and a configurable proximity radius. The agreed default radius is **100 kilometres**.
- The 100 km radius is a search default, not a hardcoded eligibility rule. Keep it configurable so the product can change the default or allow a narrower/wider selection without changing ingestion rules.
- Include vacancies whose resolved place coordinates fall within the selected centre's radius. Do not include a separate place merely because it is commonly associated with the same metro or region.
- Preserve and display each vacancy's actual resolved place. A vacancy in Stellenbosch or Durbanville must not be relabelled as Cape Town; where included by distance, it remains identified by its own location.
- Use the locally stored geographic coordinates from the South African reference data. Do not add per-search or per-vacancy calls to the GeoNames service.
- This search policy does not relax the location eligibility rules, infer missing locations, or change the shared pre-persistence gate.

### REC-09 implementation checkpoints — execution plan (5 December 2026)

The checkpoints below make the dependency order explicit. Complete and verify each checkpoint before starting the next. REC-09 remains Planned until implementation evidence is recorded.

| Checkpoint                                     | Goal and deliverable                                                                                                                                                                                                                        | Exit criteria / review gate                                                                                                                                                                                                    |
| ---------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| REC-09-C01 — repository and dataset audit      | Reconfirm every active ingestion/persistence path on `dev`; inspect the official GeoNames ZA extract, its fields, populated-place coverage, aliases, collisions, version and licence; record row counts and a reproducible source checksum. | No schema or resolver assumptions remain unverified. Identify whether the ZA extract's embedded alternate names are sufficient; do not pull a worldwide dump by default.                                                       |
| REC-09-C02 — reference-data design and import  | Define the minimal PostgreSQL reference schema and metadata; build a repeatable offline importer for the filtered South African populated-place records and selected aliases.                                                               | Import is repeatable, validates source/version/checksum, reports rejected rows and collisions, and measures actual table/index size. No production import until the measured footprint and migration are reviewed.             |
| REC-09-C03 — deterministic resolver            | Implement pure normalization and resolution against the local reference data, returning structured outcomes and evidence rather than a boolean.                                                                                             | Exact unique names/aliases resolve; ambiguous, missing, unknown, country-only, province-only, remote and verified international inputs do not qualify. Fuzzy candidates never auto-approve.                                    |
| REC-09-C04 — shared pre-persistence gate       | Integrate the resolver once at the common persistence boundary used by ATS and career-page ingestion. Preserve raw employer-supplied location and resolution evidence.                                                                      | Every active path is proven to pass through the gate. No adapter-specific geography rules, export-only filtering, or inference from employer/description data. Multi-location inputs are resolved independently and preserved. |
| REC-09-C05 — tests and regression verification | Add decision-table unit tests, reference-data/import tests, and persistence/adapter-path tests; run focused tests and mandatory repository quality checks.                                                                                  | All agreed cases pass; existing onboarding, extraction, deduplication, freshness and partial-run behavior remain unchanged. Record exact commands and results.                                                                 |
| REC-09-C06 — existing-data impact report       | Read-only analysis of stored vacancies against the new resolver; quantify eligible, ineligible, unresolved and multi-location records with representative evidence.                                                                         | Report only. No existing vacancy rows are updated or deleted. Any remediation requires a separate proposal and explicit user approval.                                                                                         |

**Cross-checkpoint constraints**

- C01 is the first active task. Do not design tables or implement matching before inspecting the actual extract and all current `dev` ingestion paths.
- The 100 km configurable proximity-search default is a separate search concern; it does not expand REC-09 ingestion eligibility or alter the six checkpoint sequence.
- The current repository's source-of-truth decision supersedes older Cape Town-only and broad country/province matching statements. Stale contributor instructions must be corrected before code changes so future agents do not reintroduce the old rule.
- Keep the resolver deterministic and offline at extraction time. No paid service, live geocoding call, global gazetteer import or new runtime dependency is approved.
- Do not edit applied migrations. Add a new numbered migration only after C01/C02 establish the schema and measured storage impact.
- A location-resolution failure must not be disguised as a successful eligible vacancy. Define how rejected and unresolved counts are surfaced in extraction diagnostics before C04 is considered complete.
- The existing database population is read-only throughout REC-09. C06 is an impact report, not a cleanup operation.

## Operating schedule and hosting boundary

The current recurring-extraction workflow is manually initiated by the existing admin button. Automated scheduling is deferred until the application is hosted and a scheduler/worker has been implemented, tested and explicitly accepted.

The approved target is two starts per day, 12 hours apart: 06:00 and 18:00 in `Africa/Johannesburg`. Each run has a maximum duration of one hour, is protected against overlap and exits as soon as its work is complete. The future scheduler must invoke the same recurring-extraction workflow as the manual button. This milestone does not activate scheduling or define an automatic post-extraction trigger.

Onboarding and initial extraction remain unchanged and out of scope.
