# Special Milestone — Shared AI Foundation and Run Operations

**Identifier:** SPECIAL-AI-RUN-OPERATIONS  
**Priority:** Immediate — next implementation priority on `dev`  
**Status:** Not started  
**Decision date:** 2 December 2026  
**Scope:** Shared AI capability architecture and reliable, controllable extraction runs

## Purpose

Establish one consistent AI integration boundary across Scout and make extraction runs observable and controllable. This is a focused special milestone, not a new phase at the end of the roadmap. Work begins immediately and takes priority over the previously planned next adapter or unrelated roadmap tasks. Existing milestones remain in place; this milestone coordinates only the overlapping work required for these foundations.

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

## Explicit non-goals

- Do not activate automatic scheduling in this milestone.
- Do not build a separate Operations page.
- Do not redesign unrelated Companies, Jobs, onboarding or review workflows.
- Do not introduce microservices, message brokers, paid queues or new hosted infrastructure without a demonstrated need and explicit approval.
- Do not delete employer/source records or historical extraction evidence.
- Do not change Thungatha publishing policy or bypass deterministic quality gates.
- Do not replace the existing crawler or ATS adapters wholesale.

## Implementation order

1. Audit existing AI call sites and extraction/run lifecycle implementation; produce a concise current-state map and identify persistence/schema changes.
2. Agree the provider-neutral AI contracts and run state-transition/recovery model before implementation.
3. Implement and test the shared AI foundation.
4. Implement durable run controls, bounded cancellation and graceful shutdown.
5. Add progressive batch persistence and source/run progress.
6. Integrate the lightweight Operations UI and non-disruptive global indicator.
7. Run regression checks across all existing adapters and workflows.

The workstreams may be split into small reviewable commits, but the milestone remains the immediate priority. Do not proceed with unrelated adapter expansion until the user reviews this milestone's implementation outcome.

## Acceptance criteria

- Every Scout AI feature uses the same provider-independent infrastructure; no feature calls a provider SDK directly.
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
- Relevant backend/frontend tests, mandatory line-limit and naming checks, and adapter regression checks pass. Exact commands and results are recorded.
- No scheduler is activated and no unapproved paid resource is introduced.

## Evidence and review

Record each checkpoint's changed files, schema/migration impact, tests, commands, CI evidence, known limitations and user review. Status remains **Not started** until implementation begins; it must not be marked Accepted without verified evidence and explicit user acceptance.
