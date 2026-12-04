# Special Milestone — Post-Extraction Cleaning

**Identifier:** SPECIAL-POST-EXTRACTION-CLEANING  
**Priority:** Planned — follows recurring extraction  
**Status:** Proposed for review  
**Decision date:** 4 December 2026  
**Scope:** Pre-AI eligibility filtering and mandatory AI cleaning after extraction

## Purpose

Define a separate post-extraction workflow that removes vacancies which should not consume AI processing, then uses AI to clean every remaining eligible vacancy into a consistent, concise format.

The governing objective is to minimise AI workload. AI must not be asked to process duplicate, stale, or out-of-scope vacancies. Deterministic checks and filtering must happen first.

This workflow is independent of onboarding and recurring extraction. It must not make extraction completion depend on cleaning or AI availability.

## Operating model

Scout has three distinct workflow responsibilities:

1. **Onboarding and initial extraction** — registers a company and its source, resolves source configuration and performs the initial extraction.
2. **Recurring extraction** — retrieves vacancies from already-registered sources and inserts eligible new records. It does not clean or update existing vacancies.
3. **Post-extraction cleaning** — filters out ineligible records first, then cleans the remaining vacancies using AI.

Post-extraction cleaning may run after initial or recurring extraction has completed.

## Mandatory processing order

The order is intentional. Do not send records to AI before the deterministic exclusion checks have completed.

### Stage 1 — Duplicate exclusion

- Check each vacancy against existing Scout vacancy identities before AI processing.
- A vacancy that already exists, or whose identity has existed previously in Scout, must not be sent to AI again.
- Remove/skip the duplicate incoming record; do not delete the existing canonical vacancy merely because a duplicate was encountered.
- The identity is source-scoped and based on `(source_id, external_job_id)`.
- Because deleted vacancies are permanently deleted, the implementation must determine how to recognise identities that existed previously without retaining the full vacancy. The appropriate minimal identity-history mechanism must be designed before implementation; do not assume current vacancy rows alone can detect previously deleted records.

### Stage 2 — Freshness exclusion

- Use a valid `published_at` date first.
- If publication date is missing or unusable, fall back to a valid `source_updated_at` date.
- Vacancies older than 35 days must be permanently deleted from Scout before AI processing.
- A vacancy exactly 35 days old remains eligible.
- Vacancies with no usable date after applying the fallback must remain in Scout, be excluded from AI processing, and be left for the user to review and delete manually.
- Unknown-date vacancies must not be automatically deleted or sent to AI.

### Stage 3 — South Africa scope exclusion

- Vacancies for companies/roles outside South Africa must be permanently deleted from Scout before AI processing.
- Only vacancies within the South African scope proceed to cleaning.
- The exact location evidence and handling of ambiguous or remote/multi-location vacancies must be specified during the policy/design checkpoint. Do not invent a location or silently classify an ambiguous location as South African.

### Stage 4 — Mandatory AI cleaning

AI processes only vacancies that pass all preceding filters: unique, dated within the 35-day window, and within South Africa.

AI cleaning is mandatory for every vacancy that reaches this stage. It is not an optional feature. However, deterministic preprocessing must minimise the content sent to AI and remove work AI does not need to do.

The cleaned vacancy must contain only these job-description sections:

1. **Short role description** — a concise summary of the role.
2. **Requirements** — essential qualifications, skills and experience.
3. **Nice-to-have requirements** — desirable qualifications, skills or experience that are not essential.

**Benefits must be excluded.** Do not include a benefits section or benefits content in the cleaned description.

AI must preserve the meaning and facts in the source advert. It must not invent qualifications, skills, experience, responsibilities, salary, location or other vacancy facts. If the source does not provide a requirement, AI must not fabricate one.

### Stage 5 — Deterministic output validation and persistence

- Validate AI output against the required structure and concise-description objective.
- Reject or retry invalid output under bounded retry rules.
- Ensure benefits are absent and unsupported claims have not been introduced.
- Keep source-provided content distinguishable from AI-cleaned content, preserving provenance and the original source data according to the approved persistence design.
- Record per-vacancy outcomes and cleaning-run progress.

## AI usage minimisation

The workflow must minimise AI calls and token usage without skipping mandatory cleaning for eligible vacancies.

- Perform duplicate, date and geographic exclusion before AI.
- Use deterministic HTML/text extraction to remove scripts, navigation, boilerplate, markup and irrelevant page content.
- Send only the relevant vacancy fields and cleaned source text, not raw page HTML or unrelated metadata.
- Avoid reprocessing unchanged content by using a stable content fingerprint/version check. A vacancy whose relevant source content has not changed and has already been successfully cleaned should not consume another AI call.
- Batch eligible vacancies only where the selected model/interface supports reliable independent outputs and bounded failure handling.
- Use bounded token limits and concise structured output.
- Retry only failed or invalid vacancy outputs, not the entire batch.
- Do not call AI for duplicates, stale vacancies, out-of-scope vacancies, or unknown-date vacancies awaiting manual deletion.

AI is mandatory for each eligible vacancy requiring cleaning; deterministic preprocessing and validation reduce unnecessary AI work but do not replace the AI cleaning step.

## Deletion and data safety

- Deletion is permanent within Scout's own database. There is no vacancy archive/restore workflow.
- The duplicate rule removes the duplicate incoming record or prevents it from being retained; it must not delete the existing canonical vacancy.
- Stale and out-of-South-Africa vacancies are permanently deleted from Scout as part of this post-extraction policy.
- Unknown-date vacancies are retained for manual user review/deletion and are not AI-processed.
- Never mutate another application's database.
- Do not delete records solely because a cleaning run failed, was interrupted, or AI was unavailable.
- Deletion reasons and counts must be attributable to a cleaning run and rule. The minimal identity history needed for duplicate detection must not preserve full deleted vacancy content.

## Failure handling and reporting

- Extraction and cleaning remain separate. A cleaning failure must not retroactively change the extraction outcome.
- A failed, partial, interrupted or cancelled cleaning run must not trigger unrelated deletions.
- Complete deterministic prefiltering before dispatching eligible records to AI, and make deletion operations bounded and attributable.
- Report at least: duplicate skips, stale deletions, out-of-scope deletions, unknown-date records held for manual review, AI-eligible records, AI successes, AI failures and validation failures.
- Preserve already completed safe work when a later record or batch fails.
- AI unavailability must be reported as a cleaning failure for eligible records; it must not silently mark them clean.

## Checkpoints

### CLEAN-01 — Confirm policy and location semantics

- Confirm the source of truth for South African scope (company location, job location, or both).
- Define handling for remote, nationwide, multi-location and ambiguous-location vacancies.
- Confirm the reference time/timezone used for the 35-day calculation.
- Define the minimum identity history required to recognise previously existing/deleted vacancy identities.

**Acceptance:** Explicit, testable duplicate, freshness and geographic exclusion rules, including ambiguous cases.

### CLEAN-02 — Workflow and persistence design

- Inspect current vacancy schema, deletion semantics, provenance and extraction boundaries.
- Design safe permanent deletion for stale and out-of-scope vacancies.
- Design duplicate recognition across current and previously deleted records without retaining full deleted vacancy content.
- Design idempotent cleaning runs, content fingerprints, progress, retries and AI cost controls.

**Acceptance:** Reviewed design proving that all deterministic filters run before AI and that extraction remains isolated.

### CLEAN-03 — Deterministic prefiltering and preparation

- Implement duplicate, freshness and South Africa eligibility checks.
- Retain unknown-date vacancies for manual review without sending them to AI.
- Remove irrelevant HTML and boilerplate deterministically.
- Produce a minimal, relevant AI input for each eligible vacancy.

**Acceptance:** Tests prove that excluded and unknown-date records never reach AI, while eligible unique records do.

### CLEAN-04 — Mandatory AI cleaning

- AI-clean every vacancy that passes the prefilters.
- Produce only the short role description, Requirements and Nice-to-have requirements.
- Exclude benefits.
- Preserve source facts and distinguish generated output from source data.
- Use bounded token limits, retries and per-vacancy failure isolation.

**Acceptance:** Every eligible vacancy receives AI cleaning; output is concise, correctly structured and factually grounded.

### CLEAN-05 — Validation, reporting and acceptance

- Validate output structure, factual constraints and absence of benefits.
- Verify idempotency and that unchanged cleaned content does not trigger repeated AI calls.
- Verify deletion, unknown-date manual-review, partial-failure and cancellation behavior.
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

Recurring extraction remains responsible only for retrieving and inserting eligible new vacancies. It must finish and report its own outcome without waiting for cleaning.

Post-extraction cleaning is a separate downstream workflow. Its permanent deletion rules apply only after extraction, never as part of recurring extraction itself.
