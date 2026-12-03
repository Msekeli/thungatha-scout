# Special Milestone — Recurring Vacancy Extraction

**Identifier:** SPECIAL-RECURRING-EXTRACTION  
**Priority:** Immediate — current implementation focus on `dev`  
**Status:** Proposed for review  
**Decision date:** 4 December 2026  
**Scope:** Recurring extraction for companies and sources already registered in Scout

## Purpose

Establish a focused implementation contract for recurring vacancy extraction. The objective is to reuse the working onboarding and extraction foundations wherever appropriate, while avoiding repeated discovery work, unnecessary network requests, long-running operations and timeouts.

This is a dedicated special milestone. It does not replace the repository source of truth or the numbered roadmap. It records the agreed scope, boundaries, implementation approach and acceptance criteria for this work.

## Operating model

Scout has three distinct workflow responsibilities:

1. **Onboarding and initial extraction** — registers a company and its source, resolves the source configuration and platform/adapter, and performs the initial extraction. This workflow is already working and is explicitly out of scope for this milestone.
2. **Recurring extraction** — revisits companies and sources that are already registered and configured. This is the only workflow being implemented in this milestone.
3. **Post-extraction** — a separate future responsibility for enrichment, AI analysis, quality review, exception handling and lifecycle decisions. It is not part of recurring extraction.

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

## Freshness admission policy

- A vacancy dated exactly 35 days before the extraction reference time is eligible.
- A vacancy older than 35 days is not admitted as a new vacancy.
- Use a valid `published_at` value first.
- If publication date is missing or unusable, fall back to a valid `source_updated_at`.
- If neither date is usable, admit the vacancy and record its date as unknown/unclassified.
- This is an admission rule for incoming vacancies only. It is not a retention, cleanup or deletion rule for existing records.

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
3. The vacancy INSERT path appeared to omit the required `source_url` column even though the schema defines it as non-null. Verify the current mapper, SQL and migration before changing persistence.
4. The generic career-page staging path appeared to import a missing `extraction_source_eligibility` module/definition. Verify this separately; do not broaden this milestone into onboarding/crawler repair.
5. The batch progress path may count intentionally incomplete delegated generic-page runs as failures. Verify before changing progress semantics.
6. A legacy chunk-persistence module appeared unused and incompatible with the current upsert signature; do not reuse it without a complete reference and contract audit.

## Implementation checkpoints

### REC-01 — Current-state verification and execution boundary

- Re-read repository instructions and this milestone.
- Inspect the current `dev` working tree, active extraction call graph, adapters, persistence SQL/schema, run finalisation and progress contracts.
- Confirm the exact safe reuse path for configured ATS sources.
- Identify any onboarding-shared function that cannot safely be reused without separating responsibilities.
- Record the smallest file-level change plan before editing.

### REC-02 — Insertion-only persistence

- Add a persistence operation that inserts new source/job identities without updating existing records on conflict.
- Preserve the database uniqueness constraint as the final duplicate guard.
- Resolve any verified schema/INSERT mismatch, including `source_url`, with focused tests.
- Ensure chunk retries and concurrent source work remain idempotent.

### REC-03 — Recurring extraction execution

- Route the recurring batch path through known registered source configuration and the existing adapter retrieval implementation.
- Reuse normalisation, validation and freshness components.
- Avoid onboarding discovery and platform re-identification for known configured ATS sources.
- Keep generic career-page behaviour unchanged unless a separate, explicitly reviewed decision is made.

### REC-04 — Extraction finalisation and reporting

- Separate extraction outcome finalisation from vacancy lifecycle reconciliation.
- Ensure recurring extraction cannot update, expire, archive or delete existing vacancies.
- Report inserted, skipped-existing, rejected-by-freshness and source/run failure outcomes accurately using the existing contracts where possible.
- Keep source failures isolated and progress durable.

### REC-05 — Review and acceptance

- Review the complete diff for scope creep and onboarding regressions.
- Run focused tests for insertion-only behavior, freshness boundaries, duplicate conflicts, source failures, partial runs and finalisation.
- Run required repository quality gates.
- Record exact commands and observed results.
- Leave the milestone In review until the user explicitly accepts it.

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
