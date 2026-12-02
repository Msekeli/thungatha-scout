# Extraction Run Operations — Design Proposal

**Status:** Proposed for review; no schema changes implemented  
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
