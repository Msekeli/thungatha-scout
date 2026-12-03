# Vacancy Retrieval Failure Investigation

**Investigation date:** 3 December 2026
**Branch inspected:** `dev`
**Repository HEAD inspected:** `fc76a22f33a5ab00d39720de61531e86bf93ce48`
**Scope:** repository implementation and checked-in evidence; no production database, runtime logs, or named incident source was available in this investigation.
**Change boundary:** investigation document only; no application behavior, tests, configuration, or migrations were changed.

## 1. Executive summary

The central question—whether a particular company had no vacancies or Scout failed to retrieve them—cannot be answered for the reported incidents from the evidence available here. The reported messages identify coarse outcomes, but include no company/source IDs, batch IDs, timestamps, deployed revision, request-stage records, or source snapshots. No database or production log query was available. Therefore, none of the reported zero-retrieval cases can responsibly be called a genuine empty result.

The repository does contain useful outcome distinctions. Workday, Workable, and Greenhouse classify common HTTP failures, transport failures, timeouts, malformed responses, and complete empty responses separately. A failed or partial adapter result is marked incomplete; complete-success-only reconciliation is intended to protect vacancies from incomplete inventories. Focused existing tests for these cases pass (33 tests; see Verification).

Important reliability and evidence limitations remain:

- Workday performs up to 20 detail requests concurrently for each group of listed jobs. Requests have a 20-second client timeout, but there is no whole-source deadline, retry/backoff, or recorded request-stage timing. Its documented 2,000-job cap correctly produces a partial result rather than an empty/success result.
- Heartbeats run in a separate asyncio task every 15 seconds by default, while the stale threshold defaults to 90 seconds. Slow asynchronous HTTP waits do not inherently stop the heartbeat, but synchronous database calls run on the same event loop. A failed heartbeat task is not supervised or restarted.
- Stale recovery and shutdown mark a batch interrupted without first stopping the active source operation. In addition, complete-inventory cleanup is called before the finalizer checks whether the parent batch is still running. This creates a code-proven race in which an in-flight source may delete old vacancies after its batch has become interrupted.
- A separate persistence path deletes an existing vacancy as soon as an incoming normalized vacancy is not recognized as South African—even if the overall source response is partial. This can remove an existing row when location evidence is absent or misnormalized.
- The diagnostic change from commit `ad9f5b3d3bda197d80f16ca67aac563a42b39c71` is present in the inspected `dev` checkout and imported by the batch worker. It logs unexpected exceptions caught at the worker boundary. Expected HTTP errors and timeouts are converted into adapter results before reaching that logger. The deployed runtime revision is unknown, so its presence in the process that produced the reports is not established.
- The static employer/source registry contains 16 Workday and 2 Greenhouse sources, but no Workable source. Runtime-created sources may differ from this registry; the registry cannot identify which companies produced the reported messages.

The current system can distinguish many failures from an adapter-declared empty result, but cannot yet provide end-to-end proof of what the official careers page advertised, what the ATS listed, which records failed normalization, and where each normalized vacancy went. The immediate next step is to obtain incident-linked run records and deployed revision evidence, then address the interruption/cleanup race before broadening concurrency or changing adapter behavior.

## 2. Retrieval lifecycle

The current path is:

1. **Batch creation and source selection.** `create_extraction_batch` snapshots registered sources and creates a worker token. There is one active batch constraint and an idempotency key. The current product rule is that every registered source is included; source-health or approval gates are not part of this flow.
2. **Scheduling.** `BatchSourceScheduler` schedules sources up to configured global and per-adapter limits. Defaults in `Settings` are three concurrent sources and one source per adapter. Pause/cancel/shutdown stop new scheduling at a boundary; active source tasks are not immediately stopped by a state change.
3. **Source run.** `ExtractionBatchWorker._extract` calls `SourceExtractionService.extract_source`, which looks up the source, creates an `extraction_runs` row, selects the registered adapter, and invokes it through `retrieve_adapter_stream`.
4. **HTTP and pagination.** Each adapter issues its own public ATS requests. Workday pages the CXS listing in groups of 20 and then fetches job details. Greenhouse requests board metadata and the jobs list. Workable requests the public account jobs endpoint once.
5. **Normalization.** Adapters map source data into `NormalizedVacancy`. Workday detail/normalization errors and Workable mapping errors make the overall result incomplete/partial; Greenhouse mapping exceptions become an adapter retrieval failure.
6. **Freshness, location, and persistence.** `VacancyChunkWriter` applies the configured freshness/location policies, upserts accepted records in chunks, and records received/inserted/updated/unchanged/excluded counts. The current freshness window is 35 days. A missing published and source-updated date is treated as fresh. Persistence eligibility is based on recognized South African location, not Cape Town alone.
7. **Inventory cleanup.** A complete `success` or `empty` adapter result triggers `cleanup_after_complete_inventory`, which calls `delete_expired_vacancies` for the source. That query physically deletes records outside the freshness window.
8. **Outcome recording.** `ExtractionRunRepository.finish` records the adapter outcome and counts. Only complete `success`/`empty` runs are eligible for missing-vacancy reconciliation. Batch progress aggregates the latest child outcome and its counters.
9. **Batch completion.** The worker marks the batch `succeeded`, `partial`, or `failed` from source results. It marks a stopping run `interrupted`. An individual ordinary exception is normally caught at the source boundary and written as `transient_failure`.
10. **History and UI.** The batch API returns batch and per-source progress; source history returns persisted extraction runs. The UI shows outcomes and some counters, but does not retain or present all adapter inventory evidence.

Relevant implementation: `backend/scout/vacancy_ingestion/extraction_batch_start.py`, `extraction_batch_scheduler.py`, `extraction_batch_worker.py`, `source_extraction_execution.py`, `source_extraction_service.py`, `adapter_retrieval.py`, `vacancy_chunk_writer.py`; persistence in `backend/scout/persistence/extraction_run_finish_operations.py`, `vacancy_ingestion_operations.py`, `vacancy_retention_operations.py`, and `extraction_batch_recovery_operations.py`.

## 3. Source-by-source investigation

| Adapter                   | Current retrieval and failure behavior                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | What can be concluded about the reported incident                                                                                                                                                                                                                                                                                       |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Workday**               | `WorkdayCxsClient` uses an async HTTPX client with a 20-second request timeout. Listing requests are paginated by 20; `RESULT_CAP` is 2,000. The listing verifies reported total versus collected postings and returns `partial` if the cap is reached or inventory is inconsistent. `WorkdaySourceAdapter.retrieve_stream` fetches details in `asyncio.gather` groups of up to 20. HTTP 401/403 map to `blocked`, 404 to `not_found`, 429 to `rate_limited`, 5xx to `transient_failure`; timeout and transport errors are incomplete failures. Detail/normalization errors are counted only in a generic detail string and make the result incomplete. | The user-reported HTTP 429 is consistent with the implemented `rate_limited` mapping, but no incident response, source ID, `Retry-After`, or request stage is available to verify it. A timeout is recorded as a transient failure; the persisted detail distinguishes listing from detail timeout but not connect versus read timeout. |
| **Workable**              | One request to `https://www.workable.com/api/accounts/{slug}?details=true`, with a 15-second timeout and up to three redirects. Transport/timeout errors become `transient_failure`; 401/403 become `blocked`, 404 `not_found`, 429 `rate_limited`, 5xx `transient_failure`. A valid `200` response with a `jobs` array is treated as complete; an empty array becomes `empty`. Mapping errors produce `partial`. The response has no recorded page count or independent total in the extraction history.                                                                                                                                               | The generic “request failed or timed out” message is consistent with code, but does not establish DNS, connection, or read-timeout cause. There is no Workable entry in the checked-in employer/source registry, so the incident may refer to a runtime-added source; its identity is unavailable.                                      |
| **Greenhouse**            | Uses two sequential async HTTPX requests (board metadata, then `/jobs?content=true`) with a 15-second timeout per request and redirects disabled. It compares returned job count with `meta.total`; a mismatch is partial. HTTP 403, 404, 429, and 5xx have explicit outcomes. Timeout and transport exceptions become `transient_failure`. **HTTP 401 is not in the explicit access-error mapping and therefore becomes `malformed`.**                                                                                                                                                                                                                 | The reported generic failure/timeout is consistent with the adapter’s transient outcome, but there is no incident detail to establish the actual cause. A 401 would be mislabeled as malformed in current code.                                                                                                                         |
| **Other shared adapters** | Lever and Teamtailor also use the shared batch worker and persist through extraction runs; their adapter-specific request behavior is outside the main examples. Career-page crawling has separate observations/staging. Their worker heartbeat, stale-recovery, and batch-stop risks are shared.                                                                                                                                                                                                                                                                                                                                                       | No incident evidence identifies another adapter or source. No claim is made about a particular Lever, Teamtailor, or career-page failure.                                                                                                                                                                                               |

No adapter performs a bounded retry for these ATS HTTP failures. In particular, rate-limit responses are not retried using `Retry-After`. The Workday `asyncio.gather` call and detail request fan-out are evidenced in `workday_source_adapter.py`; this is a plausible contributor to rate limiting, not proof that it caused the reported 429.

## 4. Worker reliability

### Heartbeat behavior

`ExtractionBatchWorker.run` starts `_heartbeat` as a separate asyncio task before executing the batch. `_heartbeat` sleeps for `extraction_heartbeat_seconds` (default 15 seconds) and writes the batch heartbeat. `ExtractionBatchService.get/current` invoke stale recovery when a batch is read; the default `extraction_stale_after_seconds` is 90 seconds. These are configurable defaults, not confirmed production settings.

The Workday, Workable, and Greenhouse HTTP calls are asynchronous. A slow awaited HTTP request by itself yields control to the event loop, so it should not by itself prevent the heartbeat coroutine from running. There is no per-source wall-clock deadline, however, and a long Workday inventory can span many listing and detail requests. Synchronous Psycopg connection/query work is performed from async worker/source paths; a blocked database operation can delay the same event loop and therefore the heartbeat.

If a heartbeat write raises, `_heartbeat` exits. The worker does not monitor or restart that task. Its final `gather(..., return_exceptions=True)` consumes exceptions during shutdown. A missed heartbeat can therefore result from heartbeat/database failure even if the source task continues.

### Stale recovery, shutdown, and cancellation

- `recover_stale` changes the parent to `interrupted` and marks running child rows `transient_failure`, but does not cancel an in-process source task. The scheduler stops adding work after it observes a non-running parent; a source already in flight can continue.
- Shutdown calls `_interrupt` and sets the stopping event before waiting for the configured grace period. The current source may continue during that wait; task cancellation is requested only after the grace deadline.
- The scheduler cancels all active source tasks if an exception escapes a scheduled extraction task. Ordinary adapter/source exceptions are generally converted into result records or caught by `_extract`, so one expected source failure normally does not interrupt other sources. A failure while writing the fallback run or recording source progress can still escape and cancel the other active tasks.
- A process death stops local tasks. Recovery is request-driven through batch `get/current` calls; the repository contains no independent periodic stale-run watchdog.

### Confirmed cleanup race

In `execute_source_extraction`, a complete `success`/`empty` adapter result calls `writer.cleanup_after_complete_inventory()` **before** `finish_source_extraction` invokes `ExtractionRunRepository.finish`. The finalizer checks the parent batch state and downgrades `complete` if the batch is no longer running, but that check happens after cleanup. Since stale recovery and shutdown can mark the parent interrupted while an active source continues, cleanup can run after interruption and physically delete stale vacancy rows. This is a code-proven race; there is no incident evidence proving it occurred.

There is a second, separate deletion path: `VacancyIngestionOperations.upsert_batch` immediately deletes an existing source/job row when the incoming location is not recognized as South African. This happens while a chunk is persisted, independent of whether the overall adapter inventory is complete. A missing or misnormalized location in a partial response can therefore remove an existing record. The behavior requires review; it was not changed in this investigation.

## 5. Vacancy availability verification

### Incident evidence available

The examples supplied describe adapter errors and a heartbeat-expiration message, but do not include company names, source IDs, batch IDs, timestamps, or source URLs. The checked-out repository has no incident-linked extraction rows, production logs, raw ATS response snapshots, careers-page captures, or deployment revision metadata. No database query or live production connection was performed.

The checked-in registry (metadata updated 12 November 2026) has 16 Workday sources and 2 Greenhouse sources, with no Workable source. It contains historical verification notes—for example, Old Mutual listing 616 jobs over 31 pages, Mondelez 1,423 over 72 pages, and PwC reporting 3,751 against the adapter’s 2,000-result cap. Those notes are not timestamped incident snapshots and do not establish which jobs were visible during the reported 24–48-hour window. The absence of a Workable registry entry does not rule out an administrator-added runtime source.

| Comparison point                                            | Result                                                                                                                                                                                                         |
| ----------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Official careers page advertised vacancies at incident time | **Not established.** No affected company or incident-time capture was supplied.                                                                                                                                |
| ATS endpoint response and completeness                      | **Not established for incidents.** Adapter contracts and historical registry notes are available, but no incident response body, HTTP status record, page count, total, or timestamp is available.             |
| Vacancies received by Scout                                 | **Not established for incidents.** No incident batch/source run records were available. In code, `jobs_received` counts normalized candidates passed to the chunk writer; it is not the raw ATS listing count. |
| Candidates rejected during normalization/detail retrieval   | **Not established quantitatively.** Some adapters include a generic error count in `detail`, but there is no durable per-stage rejected count or structured rejection reason.                                  |
| Freshness exclusions                                        | The code uses a 35-day window. Correctly parsed postings from the previous 24–48 hours should pass freshness. Actual incident counters/date mappings are unavailable.                                          |
| Location exclusions                                         | Persistence accepts recognized South African locations. An unknown/non-South-African location can be excluded; incident vacancy locations and persisted counters are unavailable.                              |
| Inserted, updated, unchanged, or deleted rows               | Code records some of these counts, but incident database evidence is unavailable. The location-based delete path does not have a dedicated deletion counter.                                                   |

Accordingly, **zero received is not evidence of an empty source**. Only an adapter result with `complete=true`, outcome `empty`, and a successfully parsed complete source response can be treated as an adapter-declared empty inventory. Even that establishes what the configured ATS endpoint returned, not that every vacancy on the employer’s official careers page was represented by that endpoint.

For a correctly parsed date, a vacancy published yesterday is within the 35-day freshness window. It could still be lost before persistence through source mapping/listing incompleteness, detail or normalization failure, or location exclusion. Which, if any, occurred for the reported vacancies remains unknown.

## 6. Root causes and confidence

### Confirmed repository behavior

1. **HTTP 429 is not represented as an empty result** for Workday, Workable, and Greenhouse. Each maps it to `rate_limited` with `complete=false`; focused adapter tests exercise this behavior.
2. **Transport/timeouts are incomplete failures**, not successful empty responses. The code does not preserve DNS/connect/read subtype consistently.
3. **Workday can be rate-limit intensive:** up to 20 concurrent detail requests per source, plus paginated listing, with no ATS retry/backoff or whole-source time limit. This is a mechanism, not a confirmed incident cause.
4. **A Workday listing at or above the 2,000-result cap is partial**, not complete/empty. The registry records a historical PwC example of this limit.
5. **Batch stale/shutdown transitions do not immediately stop the active source**, and complete-inventory cleanup precedes the final parent-state check. This creates the cleanup race described above.
6. **Location-based deletion is not gated by complete inventory.** Existing rows can be deleted on an incoming non-South-African/unknown location during partial processing.
7. **Greenhouse HTTP 401 is categorized as malformed**, unlike Workday and Workable, which categorize 401 as blocked.
8. **The logging implementation from `ad9f5b3d3bda197d80f16ca67aac563a42b39c71` is present in current `dev`.** `ExtractionBatchWorker` imports `log_batch_source_failure`. The helper logs sanitized exception detail and a traceback only for exceptions caught at the worker source boundary. Expected adapter timeouts and HTTP responses are converted to outcomes inside adapter/client code and normally do not reach this logger.

### Probable contributors, not incident-confirmed

- Workday’s parallel detail fan-out and absence of rate-limit backoff may contribute to intermittent 429 responses.
- Large Workday boards may produce long source durations because each listing page and many detail calls are separate requests, and there is no total source deadline.
- A heartbeat write/database stall, event-loop blockage by synchronous persistence, or an unsupervised heartbeat task failure may contribute to stale-run detection.
- If an in-flight source continues after interruption, the code-level cleanup race may explain some vacancy loss. No incident record shows whether it happened.

### Unresolved incident causes

For each supplied error example, the actual company, source, timestamp, request stage, deployed code revision, HTTP response/exception subtype, retry history, adapter completeness, and database effects are unknown. Therefore, none can be definitively classified as “no vacancies,” network/DNS failure, connection/read timeout, rate limit, normalization failure, freshness/location exclusion, persistence failure, or worker crash beyond the high-level outcome stated in the example.

## 7. Evidence and examples

- **Reported Workday HTTP 429:** user-supplied example; consistent with `workday_response_mapper.classify_http` and `test_workday_failure_outcomes.py`. No batch/source ID, response headers, or ATS inventory is available.
- **Reported Workday listing timeout:** user-supplied example; consistent with `retrieve_workday_listing`, which returns `transient_failure` and detail “Workday listing timed out.” The client timeout is 20 seconds per request. No exact incident duration or exception subtype is available.
- **Reported Workable request failure/timeout:** user-supplied example; consistent with `WorkablePublicJobsClient.retrieve`, which returns `transient_failure` and combines transport and timeout into “Workable request failed or timed out.” Client timeout is 15 seconds.
- **Reported Greenhouse request failure/timeout:** user-supplied example; consistent with `GreenhouseAdapter.retrieve`, which returns `transient_failure` and the same generic request-failed-or-timed-out description. Client timeout is 15 seconds per request.
- **Reported heartbeat expiration:** user-supplied example; the exact text is implemented in `ExtractionBatchRecoveryOperations.recover_stale`: “Worker heartbeat expired; manual review is required.” The default stale threshold is 90 seconds, but production settings and parent/child run IDs are unavailable.
- **Diagnostic commit:** `ad9f5b3d3bda197d80f16ca67aac563a42b39c71` added `log_batch_source_failure` in `extraction_error_diagnostics.py`. Current `dev` HEAD is `fc76a22f33a5ab00d39720de61531e86bf93ce48`, and the worker imports the helper. No runtime release/worker revision was available to confirm deployment.
- **Repository milestone evidence:** `milestones/SPECIAL-AI-RUN-OPERATIONS.md` reports implementation complete but status “In review,” with live PostgreSQL concurrency/recovery smoke tests and live ATS extraction still outstanding. It also documents an earlier batch source-lookup failure that was fixed; that historical incident does not establish the cause of the current examples.

## 8. Impact assessment

- **Coverage:** a failed or partial run can leave newly advertised vacancies undiscovered. The current source outcome usually distinguishes such a run from a successful empty result, but the absence of request-stage/ATS inventory data prevents a user from proving where vacancies disappeared.
- **Freshness:** there is no source-level total duration bound. A long source may delay later source coverage or finish after a user expects the manual run to complete. Request timeouts bound individual HTTP calls, not the complete source or batch.
- **False empty interpretation:** the UI has outcome and completeness data, so it need not infer emptiness from the received count alone. However, the word “received” is not the original ATS listing total, and the complete/empty proof is not linked to an external source snapshot.
- **Retention:** complete-only cleanup is intended to avoid removing vacancies after failed inventories, but the parent-interruption ordering race and immediate location-based delete create paths that need remediation and regression protection.
- **User confidence:** current history can show a generic failure or an adapter-declared empty outcome, but cannot always explain request phase, partial page counts, normalization rejects, or why one source returned zero persisted records.

## 9. Prioritized remediation plan

These are recommendations only; no fix is implemented or approved by this report.

1. **Fence persistence and cleanup against parent state (highest priority).** Make cleanup/reconciliation atomic with the final complete-success transition, and ensure an interrupted/stale worker cannot continue writing or delete rows. Add a worker lease/fencing check to writes or otherwise ensure stale recovery cancels/invalidates the active source. Review location-based physical deletion separately; do not treat unknown location as proof that an existing vacancy should be removed during a partial run.
2. **Make heartbeat failure observable and bound source execution.** Supervise heartbeat task exceptions, log/record heartbeat write failures, and use bounded source-level deadlines/cancellation that match the batch stale policy. Ensure synchronous database work cannot silently starve heartbeat monitoring; preserve committed chunks while marking interrupted work incomplete.
3. **Reduce Workday rate-limit risk without blindly increasing concurrency.** Measure per-source request counts, status codes, latency, and retry-after values. Add conservative, bounded, adapter-specific retry/backoff for transient/rate-limited responses if approved; put a separately bounded cap on Workday detail fan-out and verify it against observed limits.
4. **Improve failure classification at the HTTP boundary.** Preserve exception subtype (DNS/connection/connect timeout/read timeout), request stage (listing/detail/page), status code, retry-after, attempt, duration, and Workday offset/total. Align Greenhouse 401 classification with other access errors. Keep diagnostics sanitized and never log credentials or unnecessary vacancy data.
5. **Persist complete source accounting.** Store reported/listed total, pages fetched, raw postings seen, normalized candidates, rejected candidates by reason/stage, deduplicated IDs, freshness/location exclusions, and inserted/updated/unchanged counts. Preserve `complete` independently from the numeric counts and use it to qualify empty results.
6. **Align operational UI with these states.** Display complete-empty only when a source completed successfully with zero ATS vacancies; label zero received from any incomplete run as “retrieval failed/partial,” show request-stage details and exclusion/rejection counts, and make interrupted parent/child status explicit.
7. **Verify deployed schema and revision.** Confirm which migration version is applied to the dedicated Scout database and the exact code revision/settings of the worker producing errors before interpreting live counters or claiming the `ad9f5b3` diagnostic change is active.

## 10. Regression test plan

1. **No false empty:** for each adapter, test valid complete empty payload versus timeout, DNS/transport error, 401/403, 404, 429, 5xx, invalid JSON, and incomplete pagination. Assert only the successful complete zero-inventory response is `empty` and complete.
2. **ATS completeness:** test Greenhouse `meta.total` mismatch and 401; Workable empty versus malformed jobs array and mapping rejection; Workday multi-page totals, early empty/malformed pages, 2,000-result cap, missing `externalPath`, duplicate paths, detail 429/timeouts, and mixed successful/failed details.
3. **Workday request pressure:** assert detail concurrency stays within a reviewed cap; exercise bounded backoff and `Retry-After` handling with deterministic mocked time. Do not rely on live ATS tests for unit coverage.
4. **Heartbeat:** run a slow async adapter request and verify heartbeats continue; inject heartbeat database failures and verify they are surfaced/recovered rather than silently ending the heartbeat task. Test a blocked/slow persistence operation against stale detection.
5. **Source isolation:** run concurrent sources where one adapter returns a normal failure and verify other sources complete. Separately inject failure into fallback run persistence/progress recording and assert the resulting batch state and cancellation behavior are explicit.
6. **Interruption and shutdown safety:** recover a stale batch while an adapter is in flight; request shutdown while a source is in flight; then verify the source is cancelled/fenced, the batch remains interrupted, and no completion cleanup or missing-vacancy reconciliation occurs.
7. **Vacancy retention:** prove partial, failed, cancelled, and interrupted runs cannot delete/expire existing vacancies. Test unknown/missing location on an existing ID explicitly. Verify cleanup only follows a complete successful inventory and has a durable count/reason.
8. **Accounting/UI contract:** test listed, normalized, rejected, freshness-excluded, location-excluded, inserted, updated, unchanged, and empty values independently; ensure the UI never presents `received=0` as “no vacancies” for incomplete/failed runs.
9. **Diagnostic redaction and deployment:** keep the existing token redaction tests; add tests for structured failure fields and prove the deployed revision reports its SHA/configuration without exposing secrets.

## 11. Ongoing diagnostics recommendation

### Current sufficiency

The extraction model already stores outcome, `complete`, sanitized/detail text, start/finish times, and counters for received, inserted, updated, unchanged, freshness-excluded, and location-excluded records. Batch rows store source counts, aggregate vacancy counters, current source/stage, heartbeat, and terminal detail. These are useful but insufficient to explain every no-new-vacancy result: the ATS total/pages, request stage/status/latency, normalization rejects, retries, and per-reason exclusions are not consistently persisted.

The `RecentRetrievalsPanel` displays outcome and several counters, including freshness/location exclusions. `ExtractionRunHistory` and `ExtractionBatchSourceProgress` show fewer counters; batch progress does not show the exclusion counters even though the API contract includes them. None of these panels has incident-linked ATS listing snapshots or request-stage timings. The diagnostic helper in commit `ad9f5b3` does not log expected HTTP outcomes.

### Recommended result categories and fields

Expose one durable source result with explicit `complete` status and distinguish at least:

- **Complete, non-empty:** successful source response, completeness verified to the adapter’s documented/observed contract, and one or more listed vacancies.
- **Complete, empty:** successful complete response and verified zero listed vacancies. Never infer this solely from zero normalized/received rows.
- **Partial:** some listing/detail/page data was obtained, but completeness or normalization is not complete.
- **Failed:** no usable complete inventory; include a structured category such as network/DNS, connect timeout, read timeout, authentication/access, malformed response, pagination, rate limit, or persistence.
- **Rate-limited:** preserve HTTP 429 and `Retry-After`, attempt count, and whether bounded retry was exhausted.
- **Timed out:** preserve operation stage and timeout type; distinguish per-request from whole-source deadline.
- **Interrupted:** identify parent batch interruption, heartbeat/stale detection, shutdown, cancellation, and whether any source work was still in flight.
- **Processing exclusions/rejections:** report counts and reasons separately from ATS vacancies listed and from persistence counts.

For each source run, persist correlation IDs, source and adapter identifiers/version, deployed revision, sanitized endpoint identity, started/finished timestamps and duration, request stage, page/offset/total when available, HTTP status or exception class, retry count, and explicit completeness reason. Count raw/listed items, detail attempts/successes, normalized items, rejects/dedupes, freshness/location exclusions, and database insert/update/unchanged outcomes. Avoid storing credentials or full response bodies by default; retain bounded evidence only under an approved retention policy.

The UI should present the path as a funnel—**ATS listed → normalized → eligible → persisted**—and display an explicit complete/partial/failed state at every source. “No vacancies” should be a positive, evidence-backed result, not a fallback for “nothing was received.”

## 12. Outstanding evidence

To establish what happened to the affected companies and verify the actual runtime, obtain:

1. Exact company names and Scout source IDs, plus the official careers URLs and ATS URLs associated with each incident.
2. Batch IDs and child extraction-run IDs, with start/finish timestamps and the stored outcome, `complete`, detail, and all counters.
3. Redacted application/worker logs spanning each run, including deployed Git SHA, worker/process identity, heartbeat writes, exceptions, HTTP status, request phase, elapsed time, Workday page/offset, and rate-limit headers. Do not include credentials or raw sensitive payloads.
4. The deployed worker revision and effective non-secret extraction settings, especially heartbeat interval/stale threshold, global/per-adapter concurrency, and shutdown grace.
5. The Scout database migration ledger and the affected extraction/vacancy rows for the incident period. This is required to verify whether migrations such as `0028-add-extraction-outcome-counters.sql` were applied and whether rows were inserted, updated, excluded, or deleted.
6. Incident-time official-careers-page and ATS evidence: timestamped listing counts/pages and the affected job IDs, publication dates, locations, and application links. A current page check alone cannot prove what was visible during a prior 24–48-hour window.
7. For any source reported as `empty`, the complete successful ATS response metadata (or a bounded, privacy-safe equivalent) showing that the endpoint returned a complete zero-job inventory.

Without those items, the adapter mechanisms and code-level risks can be described, but the reported incidents cannot be conclusively attributed and the presence of the diagnostic commit in the actual producing runtime cannot be confirmed.

## Verification

Focused, mocked backend tests were run from `backend/`:

```text
.venv/bin/python -m pytest \
  test-suites/unit-tests/test_extraction_batch_scheduler.py \
  test-suites/unit-tests/test_extraction_batch_reconciliation.py \
  test-suites/unit-tests/test_extraction_error_diagnostics.py \
  test-suites/unit-tests/test_source_scoped_vacancy_retention.py \
  test-suites/unit-tests/test_vacancy_chunk_writer.py \
  test-suites/unit-tests/ats-adapters/workday-adapter/test_workday_failure_outcomes.py \
  test-suites/unit-tests/ats-adapters/workday-adapter/test_workday_streaming.py \
  test-suites/unit-tests/ats-adapters/workable-adapter/test_workable_public_jobs_client.py \
  test-suites/unit-tests/ats-adapters/greenhouse-adapter/test_greenhouse_failures.py
```

Result: **33 passed in 0.76 seconds.** These tests use mocked responses and validate repository behavior; they do not prove live endpoint availability, deployed runtime behavior, database migration state, or vacancy availability on any named company careers page.

## Review status and next action

This report is an evidence-backed investigation, not acceptance of an application change or a milestone. The next action is to collect the outstanding incident evidence and review the cleanup/interruption risks. Stop before implementing any application changes until the user approves the remediation scope.
