# Special Milestone — Post-Extraction Cleaning

**Identifier:** SPECIAL-POST-EXTRACTION-CLEANING  
**Priority:** Planned — follows recurring extraction  
**Status:** Proposed for review  
**Decision date:** 4 December 2026  
**Scope:** Post-extraction eligibility classification, manual cleanup queue and mandatory AI cleaning

## Purpose

Define a separate post-extraction workflow that classifies vacancies before AI processing, keeps ineligible records out of AI, exposes them in a manageable cleanup queue, and uses AI to clean every remaining eligible vacancy.

The governing objective is to minimise AI workload. Deterministic checks must happen first. Records excluded from AI should remain visible in Scout for review and bulk management rather than being automatically and irreversibly deleted during cleaning.

## Operating model

Scout has three distinct workflow responsibilities:

1. **Onboarding and initial extraction** — registers a company and its source, resolves source configuration and performs the initial extraction.
2. **Recurring extraction** — retrieves vacancies from already-registered sources and inserts eligible new records. It does not clean or update existing vacancies.
3. **Post-extraction** — independently classifies the stored Scout vacancy population, routes ineligible records to the cleanup queue, and sends eligible records requiring cleaning to mandatory AI cleaning. It does not alter the onboarding or initial-extraction workflow.

Post-extraction may run after initial or recurring extraction, and it must also support an initial backfill over vacancies already stored before this milestone exists. It remains independent of extraction completion: it may process safely persisted records from a partial extraction, but must never infer that unreturned vacancies disappeared from an incomplete run.

Post-extraction operates on the Scout vacancy database, not merely the rows returned by the latest extraction. Its first rollout must classify existing stored vacancies, including older records that were not touched by the latest run. After that backfill, routine runs must be incremental: select new, changed, unclassified or explicitly retried records rather than resubmitting the full database.

## Extraction handoff and boundaries

- Onboarding and initial extraction are unchanged and outside this milestone's implementation scope. Post-extraction may process their safely persisted records through its independent backfill/run mechanism; this does not require changing onboarding.
- Recurring extraction is a separate, insert-only workflow for new source/job identities. It does not update existing vacancies, run AI cleaning, operate the cleanup queue or publish directly.
- Post-extraction consumes the stored Scout vacancy population, not just the latest extraction response. It can process safely persisted rows after a partial extraction, but must never infer that an unreturned vacancy disappeared.
- The strict South African populated-place resolver runs before persistence for new ingestion. Post-extraction applies that same policy to legacy/already-stored rows; it is not a second, looser admission policy.
- A cleaning failure never changes the extraction result, rolls back inserted vacancies or triggers deletion.
- Post-extraction may be run independently for backfill and incremental work. The exact automatic trigger/orchestration after recurring extraction is not defined by the recurring-extraction schedule and must be agreed before implementation.

## Mandatory processing order

Do not send a vacancy to AI before deterministic eligibility checks have completed.

### Stage 1 — Duplicate detection

- For an incoming vacancy, compare its source-scoped identity against the canonical vacancy table and retained identity history before inserting or scheduling AI. If the identity already exists, do not create a second canonical row or consume another AI call for the duplicate observation.
- During the initial backfill or later database-wide classification sweep, each stored canonical vacancy is the record being evaluated; its own presence in the vacancy table must not cause it to be classified as a duplicate of itself.
- Keep one canonical vacancy identity. Classify a genuinely redundant persisted row, where legacy data contains one, as **Duplicate** for review. Where no separate duplicate row is persisted because the uniqueness constraint rejects it at ingestion, record the skip diagnostically rather than creating a cleanup-queue row without a vacancy to select.
- Identity is source-scoped: `(source_id, external_job_id)`.
- Since vacancies can be manually deleted and later reappear in recurring extraction, design a minimal identity-history/tombstone mechanism for identities that Scout has already handled. A tombstone blocks re-insertion/reprocessing of that identity; it must not cause a surviving canonical row to be classified as a duplicate. It must not retain the full deleted vacancy content.
- Do not classify a changed version of an existing identity as new. Reprocessing changed content requires an explicit future policy.

### Stage 2 — Freshness classification

- Evaluate valid `published_at` first. If it is within the inclusive 35-day window, use it as the effective date; do not replace a recent publication date with an update timestamp.
- If `published_at` is older than 35 days, inspect `source_updated_at`. Use the update date only when it is within the inclusive 35-day window. If the update is also old or missing, the vacancy remains stale and the publication date remains the effective date.
- If `published_at` is missing or unusable, use a valid `source_updated_at` as the fallback.
- Some sources provide a publication date but no update date. The publication date remains valid and must not be treated as unknown merely because there is no update field.
- Never substitute `first_seen_at`, `last_seen_at`, `created_at` or other Scout observation timestamps.
- Vacancies whose effective date is older than 35 days receive the **Expired** cleanup-queue category and are excluded from AI.
- Exactly 35 days old remains eligible.
- This age-based **Expired** category is a cleanup classification only. It does not by itself change the vacancy lifecycle status to `expired`, prove that the employer closed the role, suppress publication, or delete the vacancy. The source-of-truth lifecycle rule still requires sufficient successful inventory evidence before a vacancy can be considered removed/expired.
- If neither date is usable, classify as **Unknown date** and exclude from AI. Do not use Scout observation timestamps to make an unknown vacancy appear fresh.
- Do not automatically delete expired or unknown-date vacancies. Keep them in the cleanup queue for the user to review and delete in bulk or individually.

### Stage 3 — Geographic classification

Apply the same strict geographic policy recorded in the Source of Truth on 5 December 2026. A vacancy is geographically eligible only when its own work-location evidence resolves to a recognised South African populated place.

- A town/city match is sufficient; province and country fields are not required.
- Country-only and province-only values are insufficient.
- Explicit remote vacancies are excluded, even when the advertisement mentions South Africa.
- Verified international, missing, unknown and ambiguous locations are ineligible. Never infer location from employer headquarters, employer address or unrelated description text.
- Resolve every supplied location independently. A verified South African populated place may qualify a multi-location vacancy, but preserve all other locations and their outcomes.
- New ingestion paths must apply this gate before persistence. This post-extraction stage applies the same rule to legacy/already-stored vacancies that predate the shared gate.
- Keep geographically ineligible legacy records in the cleanup queue for user review; do not automatically delete them.

### Stage 4 — Mandatory AI cleaning

AI processes only vacancies that pass all prior checks: unique, within the 35-day window, and within the South African scope.

AI cleaning is mandatory for every eligible vacancy whose current relevant content has not already been successfully cleaned under the current cleaning prompt/schema version. It is not a mandatory AI pass on every extraction or every stored vacancy. Deterministic preprocessing must minimise the content sent to AI.

The cleaned job description must contain only:

1. **Short role description** — concise summary of the role.
2. **Requirements** — essential qualifications, skills and experience.
3. **Nice-to-have requirements** — desirable but non-essential qualifications, skills or experience.

**Benefits must be excluded.** Do not include a benefits section or benefits content in the cleaned description.

AI must preserve source meaning and facts. It must not invent qualifications, skills, experience, responsibilities, salary, location or other vacancy facts. If the source does not provide a requirement, AI must not fabricate one.

### Stage 5 — Deterministic output validation and persistence

- Validate AI output against the required structure and concise-description objective.
- Reject or retry invalid output under bounded retry rules.
- Ensure benefits are absent and unsupported claims have not been introduced.
- Preserve the original normalized source description and its provenance separately from AI-cleaned output. Do not retain full HTML/page snapshots by default; retain additional raw evidence only under an explicitly bounded diagnostic/audit policy.
- Record per-vacancy outcomes and cleaning-run progress.
- If AI cleaning fails, classify the vacancy as **Cleaning failed**. Do not silently mark it clean or delete it.

## Cleanup queue and bulk management

The Scout UI must provide a dedicated cleanup queue for vacancies excluded from AI or requiring intervention.

Required categories:

- **Duplicate** — an identity already exists or has already been handled; retain a single canonical record.
- **Expired** — effective date is older than 35 days; this is an age-based cleanup category, not proof of lifecycle closure.
- **Geographically ineligible** — the shared location policy excludes the vacancy; retain the specific reason (remote, verified international, country/province-only, missing/unknown or ambiguous location).
- **Unknown date** — neither publication date nor fallback source update date is usable.
- **Cleaning failed** — AI or output validation did not complete successfully.

Required operator capabilities:

- View and filter vacancies by cleanup category.
- Select one or more vacancies.
- Select all vacancies in the current category/result set.
- Delete selected vacancies permanently.
- Provide a category-level **Delete all** action.
- Show the number of affected vacancies and require confirmation before permanent bulk deletion.
- Show the reason each vacancy was placed in the queue.
- Keep queue counts and selection scope clear so users know whether an action affects the current page, filtered result set, category, or all matching records.

Bulk deletion is a user-initiated operation. Post-extraction classification must not automatically delete these records.

Duplicate handling must not delete the canonical vacancy just because a duplicate was encountered. If an operator deletes a queued duplicate, preserve the canonical record. If a user permanently deletes a canonical vacancy, retain only the minimal identity history needed to prevent recurring extraction from reintroducing and reprocessing that same identity, subject to an agreed retention policy.

## AI usage minimisation

The workflow must minimise AI calls and token usage without skipping mandatory cleaning for eligible vacancies.

- Perform duplicate, freshness and geographic checks before AI.
- Do not send duplicate, expired, out-of-scope or unknown-date vacancies to AI.
- Use deterministic HTML/text extraction to remove scripts, navigation, boilerplate, markup and irrelevant page content.
- Send only relevant vacancy fields and cleaned source text, not raw HTML or unrelated metadata.
- Persist a cleaning state and a stable fingerprint of the relevant normalized source content, together with the cleaning prompt/schema version and successful output reference.
- Queue AI only when a vacancy is new and eligible, its relevant content fingerprint changes, its cleaning prompt/schema version changes, or an operator explicitly requests a retry/reprocess.
- A vacancy whose relevant content fingerprint and cleaning prompt/schema version are unchanged and whose cleaning completed successfully must not consume another AI call, even when it appears in a later extraction or a database-wide classification sweep.
- Extraction timestamps, `last_seen_at`, `last_checked_at` and batch IDs must not invalidate the cleaning cache by themselves.
- A routine extraction that adds two eligible new vacancies should normally create at most two new AI cleaning tasks; it must not reprocess all previously cleaned vacancies.
- Batch eligible vacancies only where the selected model/interface supports reliable independent outputs and bounded failure handling.
- Use bounded token limits and concise structured output.
- Retry only failed or invalid vacancy outputs, not the entire batch.
- Do not use deterministic processing as a substitute for mandatory AI cleaning of eligible vacancies.

## Data and deletion safety

- Scout has permanent deletion, not an archive/restore vacancy workflow.
- Classification into the cleanup queue is not deletion.
- Bulk and individual deletion are explicit user actions and permanently delete selected Scout vacancy records.
- Never mutate another application's database.
- Do not delete records because a cleaning run failed, was interrupted, or AI was unavailable.
- Preserve minimal identity history/tombstones for manually deleted vacancies so recurring extraction does not repeatedly reintroduce identities already handled. Do not retain full deleted vacancy content in that history.
- Record deletion reason, action time and affected counts where the existing data model permits.

## Failure handling and reporting

- Extraction and post-extraction remain separate. A cleaning failure must not retroactively change extraction outcome.
- A failed, partial, interrupted or cancelled cleaning run must not cause automatic bulk deletion.
- Classification and AI processing must be independently observable.
- Report at least: duplicate skips, expired queue count, geographically-ineligible queue count (with reason), unknown-date queue count, AI-eligible count, AI successes, AI failures, validation failures and user-deleted counts.
- Preserve completed safe work when a later record or batch fails.
- AI unavailability is a cleaning failure for eligible records, not a reason to skip them silently.

## Checkpoints

### CLEAN-01 — Policy and classification rules

- Reuse the 5 December 2026 vacancy-location rule: the vacancy's own work location must resolve to a recognised South African populated place. Do not define a separate company-location or broad South African-scope rule.
- Confirm the reference instant/timezone for the 35-day calculation and ensure it matches recurring extraction's date-selection policy.
- Define duplicate identity history and tombstone retention; the tombstone is not an archived vacancy and must not retain full deleted content.
- Define exact category semantics and whether any record can have multiple categories.
- Decide whether successful AI cleaning is a hard prerequisite for publication, or whether original source description may be used when cleaning fails. Until decided, do not implement a publication dependency based on assumption.
- Define how post-extraction is triggered after recurring extraction. Do not treat the recurring-extraction scheduler as an approved cleaning scheduler.

**Acceptance:** Explicit, testable duplicate, freshness and geographic classification rules, including ambiguous cases.

### CLEAN-02 — Cleanup queue and persistence design

- Inspect current vacancy schema, deletion semantics, provenance and extraction boundaries.
- Design category storage and query/filter behavior.
- Design safe selection semantics and category-level bulk deletion.
- Design minimal identity history to prevent deleted vacancies from reappearing as new work.
- Design idempotent cleaning runs, content fingerprints, prompt/schema-version cache keys, incremental selection, progress and bounded retries.
- Define a one-time backfill of existing stored vacancies followed by incremental processing of only new, changed, unclassified or explicitly retried records.
- Ensure database-wide deterministic classification does not imply database-wide AI reprocessing.

**Acceptance:** Reviewed design proves all filters run before AI, queue actions are scoped safely, and extraction remains isolated.

### CLEAN-03 — Deterministic classification and preparation

- Implement duplicate, freshness and South African eligibility classification.
- Retain excluded records in the cleanup queue; do not automatically delete them.
- Keep unknown-date vacancies out of AI and visible for manual review.
- Remove irrelevant HTML and boilerplate deterministically.
- Produce minimal relevant AI input for eligible vacancies.

**Acceptance:** Tests prove excluded and unknown-date records never reach AI, and queue categories/counts are accurate.

### CLEAN-04 — Mandatory AI cleaning

- AI-clean every eligible vacancy that passes prefilters and requires cleaning.
- Produce only the short role description, Requirements and Nice-to-have requirements.
- Exclude benefits.
- Preserve source facts and distinguish generated output from source data.
- Use bounded token limits, retries and per-vacancy failure isolation.

**Acceptance:** Every eligible vacancy receives AI cleaning; output is concise, correctly structured and factually grounded.

### CLEAN-05 — Cleanup queue UI and bulk actions

- Implement category views, filtering and clear category counts.
- Implement individual selection, select all and delete selected.
- Implement category-level Delete all with confirmation and clear action scope.
- Ensure duplicate cleanup cannot delete the canonical vacancy.
- Ensure permanent deletion records minimal identity history where required.

**Acceptance:** Operators can safely review and bulk-delete the intended records without deleting unrelated or canonical vacancies.

### CLEAN-06 — Validation, reporting and acceptance

- Validate output structure, factual constraints and absence of benefits.
- Verify a one-time existing-record backfill, then incremental processing of new/changed/unclassified/retried records.
- Verify unchanged cleaned content does not trigger repeated AI calls across multiple extraction runs or full deterministic classification sweeps.
- Verify queue classification, bulk deletion, identity history, partial failure and cancellation behavior.
- Review the complete diff and record verification evidence.

**Acceptance:** The user reviews and accepts the workflow. Do not mark the milestone Accepted without explicit user approval.

## Working constraints

- Work on `dev` only.
- Read and follow repository instructions and current source-of-truth documents before implementation.
- Preserve existing user changes and historical evidence.
- Keep changes small and cohesive; handwritten source files must remain within the repository's 100-physical-line limit.
- Do not run tests, builds, lint, migrations or database operations unless the user authorizes them for the relevant checkpoint.
- Do not deploy, provision infrastructure, introduce paid services or perform destructive data operations without explicit approval.
- Do not mark this milestone Accepted; acceptance belongs to the user.

## Relationship to recurring extraction

Recurring extraction remains responsible only for retrieving and inserting eligible new vacancies. Its 35-day rule is an admission check on incoming records. It must finish and report its own outcome without waiting for post-extraction processing.

Post-extraction applies a separate 35-day cleanup classification to the existing Scout vacancy population, including vacancies created before the current extraction and vacancies not returned by it. The cleanup category does not itself mutate lifecycle status or delete records. Post-extraction performs an initial deterministic backfill, then incremental deterministic classification and AI selection. AI cleaning is mandatory only for eligible new/changed content that lacks a successful result for the current content fingerprint and prompt/schema version. Unchanged successfully cleaned vacancies are skipped, regardless of how many extraction runs occur. Queue classification and user-initiated deletion must not be folded into recurring extraction.

## Publication and scheduling boundaries

AI cleaning is not publication approval. Only the existing deterministic publication policy can authorize a record to reach Thungatha; AI cannot bypass or satisfy that gate by itself. Whether successful AI cleaning is a mandatory precondition for publication remains an explicit unresolved policy decision in CLEAN-01. Do not publish raw Scout operational data or assume that a cleaning failure may be bypassed.

Recurring extraction's future schedule is two starts per day at 06:00 and 18:00 Africa/Johannesburg, 12 hours apart, with a one-hour maximum run duration. Scheduling remains deferred until the application is hosted and the scheduler/worker is implemented, tested and accepted. The schedule invokes recurring extraction; it does not, by itself, define or activate post-extraction scheduling.
