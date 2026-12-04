# Special Milestone — Post-Extraction Cleaning

**Identifier:** SPECIAL-POST-EXTRACTION-CLEANING  
**Priority:** Planned — follows recurring extraction  
**Status:** Proposed for review  
**Decision date:** 4 December 2026  
**Scope:** Cleaning and quality processing after initial or recurring vacancy extraction

## Purpose

Define a separate post-extraction workflow responsible for cleaning vacancy data after extraction has completed. This workflow must remain independent of onboarding and recurring extraction.

The purpose is to improve the quality and consistency of vacancies stored in Scout without making extraction dependent on AI, cleaning, or review operations.

## Operating model

Scout has three distinct workflow responsibilities:

1. **Onboarding and initial extraction** — registers a company and its source, resolves source configuration and performs the initial extraction.
2. **Recurring extraction** — retrieves vacancies from already-registered sources and inserts eligible new records. It must not update existing vacancies or perform cleaning.
3. **Post-extraction cleaning** — processes extracted vacancy records after an extraction run, applying explicitly defined data-quality and cleaning rules.

Post-extraction cleaning may be initiated after an initial or recurring extraction. It must not be embedded in the extraction request or block extraction completion.

## Scope

This milestone is intended to define and implement the post-extraction cleaning workflow. The exact cleaning rules, fields, transformations and handling outcomes must be agreed before implementation; they must not be inferred or invented by an implementation agent.

Potential areas for explicit decision include:

- Detecting missing, malformed, inconsistent or redundant vacancy fields.
- Normalising text and structured values while preserving the source meaning.
- Identifying low-quality or unusable job descriptions.
- Detecting records that require manual review rather than silently changing or discarding them.
- Using AI-assisted analysis or rewriting only where explicitly approved, with deterministic validation and a non-AI fallback.
- Recording what was changed, why it was changed, and whether processing succeeded or needs review.

These are candidate areas for discussion, not approved transformations or acceptance rules.

## Boundaries

- Do not change employer onboarding or initial extraction as part of this milestone.
- Do not change recurring extraction's insertion-only behavior.
- Do not make extraction success depend on cleaning or AI availability.
- Do not repeat source retrieval, platform discovery or adapter detection.
- Do not silently overwrite source facts or invent missing vacancy information.
- Do not publish vacancies or make publishing-readiness decisions unless that responsibility is separately specified and approved.
- Do not combine data cleaning with vacancy lifecycle reconciliation, expiry, or deletion without an explicit decision.
- Do not archive vacancies. Scout's vacancy deletion policy is permanent deletion within Scout's own database; this milestone does not itself authorize automatic deletion.
- Never mutate another application's database.
- Preserve an auditable distinction between source-provided data and Scout-generated or AI-generated values.

## Processing safety

- Cleaning must operate on records already persisted by Scout and must be independently observable.
- A failed, partial, interrupted or cancelled cleaning run must not cause unrelated vacancies to be changed or deleted.
- Changes should be bounded and attributable to a specific cleaning run and rule.
- Where a record cannot be cleaned confidently, preserve its data and flag it for an explicitly defined review path.
- Reprocessing must be safe and must not repeatedly degrade or rewrite already-cleaned content.
- The workflow must report processed, changed, unchanged, flagged and failed records distinctly where the agreed data model supports those outcomes.

## Checkpoints

The checkpoint breakdown is provisional and must be refined after the cleaning rules and data ownership decisions are agreed.

### CLEAN-01 — Requirements and data-quality policy

- Agree which vacancy fields are eligible for cleaning.
- Define validation rules, transformations and what constitutes a quality issue.
- Define source-data versus Scout-generated-data ownership.
- Decide which cases are automatically fixable and which require review.
- Define AI's permitted role, if any, and deterministic fallbacks.

**Acceptance:** A reviewed, field-level cleaning policy with examples and explicit non-goals.

### CLEAN-02 — Workflow and persistence design

- Inspect the current vacancy schema and extraction/run boundaries.
- Define how cleaning jobs are triggered, tracked, resumed and reported.
- Define safe update semantics and audit/change provenance.
- Ensure cleaning cannot run as part of recurring extraction finalisation.

**Acceptance:** A reviewed implementation design that preserves extraction isolation and data provenance.

### CLEAN-03 — Deterministic cleaning

- Implement only the approved deterministic validation and normalisation rules.
- Make processing idempotent and bounded.
- Preserve original/source values wherever required by the approved data model.

**Acceptance:** Focused tests demonstrate the approved transformations, idempotency and failure safety.

### CLEAN-04 — Optional AI-assisted cleaning

- Implement only AI tasks explicitly approved in CLEAN-01.
- Validate AI output against deterministic schema and policy rules.
- Handle unavailable, rate-limited or invalid AI responses without blocking extraction.
- Preserve source facts and distinguish generated content from source content.

**Acceptance:** AI output is validated, traceable and safely optional. Omit this checkpoint if AI is not approved.

### CLEAN-05 — Review, reporting and acceptance

- Provide clear outcomes for changed, unchanged, flagged and failed records.
- Verify reprocessing, partial failure and cancellation behavior.
- Review the complete diff and record verification evidence.

**Acceptance:** The user reviews and accepts the cleaning workflow. Do not mark the milestone Accepted without explicit user approval.

## Working constraints

- Work on `dev` only.
- Read and follow repository instructions and the current source-of-truth documents before implementation.
- Preserve existing user changes and historical evidence.
- Keep changes small and cohesive; handwritten source files must remain within the repository's 100-physical-line limit.
- Do not run tests, builds, lint, migrations or database operations unless the user authorizes them for the relevant checkpoint.
- Do not deploy, provision infrastructure, introduce paid services or perform destructive data operations without explicit approval.
- Do not mark this milestone Accepted; acceptance belongs to the user.

## Relationship to recurring extraction

The recurring extraction milestone remains responsible only for retrieving and inserting eligible new vacancies. It must finish and report its own outcome without waiting for this cleaning workflow.

The post-extraction cleaning milestone is a separate downstream responsibility. Its rules and implementation must not be used to expand recurring extraction's scope.
