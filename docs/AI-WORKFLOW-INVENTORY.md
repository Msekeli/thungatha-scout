# Scout AI Workflow Inventory

**Status:** Full repository tree reviewed; targeted code-path audit complete; shared cache contract implemented  
**Reviewed:** 3 December 2026  
**Branch:** dev

This inventory separates implemented invocations from planned AI assistance. It does not treat provider dependencies, configuration or roadmap language as proof that a workflow currently uses AI. The backend subtree supplied by the user contains 343 paths. The full Git tree was subsequently retrieved from branch dev and contains 630 entries (571 files and 59 directories) across the repository root, backend, frontend, docs, milestones, scripts and workflows.

## Implemented AI invocations

| Capability                         | Entry point                                                                                                                                          | Inputs and output                                                                                              | Deterministic owner and failure behavior                                                                                                                                                                                                                                                                  | Verification status                                                         |
| ---------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| Vacancy-description condensation   | scout.vacancy_ingestion.vacancy_ai_enrichment.enrich_description via scout.vacancy_ingestion.vacancy_description_ai_provider.request_sections        | Long, weakly structured description; returns strict requirements, preferred_qualifications and benefits arrays | Deterministic heading/length check decides whether to call AI. Provider/cache failure returns the original description. HTML output is escaped. AI does not own vacancy identity, location, freshness, lifecycle or publication gates.                                                                    | Code present; mocked tests added; tests and provider smoke tests not run.   |
| Employer-logo candidate assessment | scout.employer_branding.logo_ai_image_assessment.ai_accepts_image via logo_ai_verification.assess_logo_image and logo_ai_clients.assess_logo_with_ai | Candidate image, MIME type and employer name; strict is_logo, confidence and reason response                   | Existing discovery/preprocessing selects candidates. SVG is rasterized before assessment. AI rejection occurs when is_logo is false or confidence is below 0.82. If AI is disabled, unavailable or rasterization fails, deterministic fallback accepts the candidate for the existing pipeline to handle. | Code present; mocked regression tests added; no live vision model verified. |

### Vacancy-description constraints and open risk

- Invocation requires at least 500 characters and fewer than two recognizable section headings.
- The prompt asks the model not to invent facts and separates mandatory requirements, optional qualifications and explicit benefits.
- Pydantic rejects empty candidate information and unexpected fields. Each generated bullet must include a verbatim source quote; the validator checks that quote against the normalized original description before caching/rendering. Cached results are revalidated against the current source. The renderer escapes model-provided text. This establishes traceability, not semantic entailment.
- The schema does not attach source quotations, source offsets or per-bullet evidence. Prompt instructions plus schema validation do not prove factual support. Treat evidence-backed output validation as an open acceptance gap.
- enrich_vacancies replaces the normalized description with condensed HTML, while persistence stores raw_payload separately. The five ATS mappers inspected (Greenhouse, Lever, Teamtailor, Workable and Workday) retain their original provider payload; the generic JSON-LD mapper retains the original JobPosting object. The source description is therefore preserved in raw_payload for these current paths. A regression test locks the enrich_vacancies contract that changing description does not replace raw_payload.
- Vacancy descriptions use the shared cache interface with the existing Scout PostgreSQL cache table; logo assessment uses the shared in-memory adapter. The cache now uses the shared task/prompt/schema/input key builder and shared Postgres cache adapter. PostgreSQL retention is capped by `AI_CACHE_MAX_ENTRIES` (default 10,000); logo memory caching is capped at 128 entries. Cache hit/miss events are emitted at debug level without logging inputs. Migration 0020's deployed state has not been verified.

### Logo-assessment constraints and open risk

- Vision requests are restricted to exact provider:model entries in AI_VISION_MODELS; image byte size and MIME type are bounded by the runtime.
- Logo results use the shared typed AIResultCache contract with a thread-safe, bounded 128-entry in-memory LRU adapter. This cache is not durable or shared across workers; cache hit/miss events are logged at debug level.
- AI can reject a logo candidate, but it cannot approve an employer, verify source ownership or change employer/source state.

## Planned or not found as an active AI invocation

| Workflow                                                  | Current evidence/status                                                                                                                                                    | Appropriate future boundary                                                                                                                                                  |
| --------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Local employer discovery and Cape Town candidate research | Planned in the special milestone. The inspected discovery documentation describes search/evidence workflows; no active AI invocation was identified in the inspected code. | AI may suggest candidate employers and careers entry points, but every identity, Cape Town connection and recruitment-history claim needs independently recorded evidence.   |
| Careers-page discovery                                    | Current architecture assigns bounded retrieval, link discovery and page inspection to Crawlee. No active AI invocation was identified in the inspected crawler code paths. | Optional assistance for ambiguous page content only; retrieval limits, source scope and evidence capture remain deterministic.                                               |
| ATS/platform identification                               | Current crawler strategy uses fingerprints, redirects, metadata, scripts, embeds and public endpoint patterns. No active AI invocation was identified.                     | AI may suggest a platform when deterministic fingerprints are inconclusive; adapter selection must validate the suggestion against registered capabilities and evidence.     |
| Employer/source classification and verification           | No active AI invocation identified in the inspected code.                                                                                                                  | AI may suggest an organization classification with cited evidence and uncertainty. It must not approve an employer/source, grant permission or replace administrator review. |
| Vacancy extraction                                        | Existing ATS adapters and deterministic parsers own retrieval and normalization. No AI extraction invocation identified beyond description condensation.                   | AI assistance may be considered for difficult public-page extraction only, with field-level evidence and strict schema validation.                                           |
| Vacancy classification and normalization                  | Planned in the project AI strategy; no active AI invocation identified in the inspected code.                                                                              | AI may suggest ambiguous fields/classifications; deterministic normalization, identity, URLs, dates, location rules and quality gates remain authoritative.                  |

"Not found" means no active invocation was found in the inspected paths and documentation. It is not a claim that a complete repository-wide search has been performed.

## Shared runtime and provider boundary

- Shared contracts: scout.ai.ai_request.AIRequest and scout.ai.ai_response.AIResponse.
- Shared result-cache contract: scout.ai.ai_cache.AIResultCache. It validates cached payloads against the requested Pydantic result schema. The bounded, thread-safe InMemoryAIResultCache is used by logo assessment; PostgresAIResultCache adapts the existing ai_enrichment_cache table for vacancy descriptions.
- Shared cache identity: scout.ai.ai_cache_keys.build_ai_cache_key includes task, prompt version, schema version, content and context with length-delimited hashing. Vacancy and logo cache keys use separate task/schema namespaces.
- Execution boundary: scout.ai.ai_runtime.execute_ai_request.
- Provider registry: scout.ai.provider_registry.
- Provider adapters: scout.ai.provider_adapters.ollama_adapter, gemini_adapter and groq_adapter. In the inspected backend tree, SDK execution is confined to these adapter modules; logo_ai_clients.py and vacancy_description_ai_provider.py delegate through the shared runtime.
- Feature-specific prompts and schemas remain in the vacancy and employer-branding domains.
- The runtime validates structured JSON, bounds input characters, image bytes and output tokens, records provider/model/usage/latency/fallback/retry metadata, and uses bounded concurrency, transient retries/backoff and configured fallback.
- The shared cache contract is `scout.ai.ai_cache.AIResultCache`; its bounded in-memory adapter is used for logo assessment, and `scout.ai.postgres_ai_cache.PostgresAIResultCache` adapts the existing Scout vacancy cache table with a configurable maximum entry count. Both use `build_ai_cache_key` with task, prompt version, schema version, content and context.
- AI_ENABLED is the master opt-in switch. A registry defect that allowed configured providers to bypass this switch was fixed; a regression test was added.
- Ollama is now the default local provider in Settings and .env.example; the sample uses Qwen 3.5 4B. Gemini and Groq remain configurable hosted providers. Explicit environment overrides remain supported. AI_ENABLED defaults to false, so existing local .env files that do not explicitly set AI_ENABLED=true will keep all AI providers disabled.
- Provider adapters are implemented but not proven against live services. No provider should be described as smoke-tested.

## Shared-runtime gaps before acceptance

1. Provider implementations are covered by mocked tests, but Ollama, Gemini and Groq still require explicit live smoke verification; model-specific structured-output and image capabilities are not proven against live services.
2. Vacancy condensation does not yet attach source quotations or offsets to each generated bullet. Preserve the original description in raw_payload and treat the condensed description as optional presentation enrichment, not verified source evidence.
3. Vacancy cache rows written with the previous key format remain in the table but are no longer cache hits after the shared task/schema-version key change. They are retained rather than destructively migrated.
4. The shared cache contract currently has two storage adapters (Scout PostgreSQL and bounded in-process memory); the storage backends are not cross-process unified. This is intentional for this increment and should be revisited only if a shared persistent logo cache is justified.
5. Verify migration 0020 against the user's intended Scout database before relying on persistent vacancy cache behavior. No database migration was run by this implementation.

## Non-negotiable boundaries

AI must not invent employer or vacancy evidence, establish source permission, approve employers/sources, change stable identity, URLs, lifecycle or freshness, bypass deterministic quality gates, write directly to the Thungatha destination, or publish records. Disabled AI, provider outage and invalid output must preserve deterministic processing.

## Backend tree coverage

The supplied tree contains 343 backend paths. It includes all backend AI modules, provider adapters, employer-branding consumers, vacancy-enrichment consumers, Workday diagnostic modules, maintenance scripts, migrations and unit/integration test paths. The six Workday diagnostic modules inspected are deterministic retrieval/normalization auditors and contain no AI provider invocation. Logo discovery and refresh remain deterministic URL/page/image candidate workflows with optional AI assessment at the candidate-validation boundary. No AI invocation was identified in the maintenance description sanitizer or Workday diagnostic workflow.

The full 630-entry tree confirms the existing top-level separation: backend, frontend, docs, milestones and scripts. The frontend discovery path (useCareersDiscovery and discovery-api-client) calls deterministic backend discovery endpoints; no frontend AI invocation or AI-specific UI workflow was found. The full tree contains no additional active AI invocation paths beyond vacancy-description condensation and employer-logo assessment; cache contracts and provider infrastructure are shared support modules, not additional AI workflows. Project docs describe further AI capabilities as planned, not implemented.

## Evidence inspected

- backend/scout/ai/ai_cache.py
- backend/scout/ai/ai_cache_keys.py
- backend/scout/ai/postgres_ai_cache.py
- backend/scout/ai/ai_execution_controls.py
- backend/scout/ai/ai_request.py
- backend/scout/ai/ai_response.py
- backend/scout/ai/ai_runtime.py
- backend/scout/ai/ai_provider.py
- backend/scout/ai/provider_registry.py
- backend/scout/ai/provider_adapters/
- backend/scout/vacancy_ingestion/vacancy_description_ai_provider.py
- backend/scout/vacancy_ingestion/vacancy_ai_enrichment.py
- backend/scout/vacancy_ingestion/vacancy_description_contracts.py
- backend/scout/vacancy_ingestion/vacancy_description_preparation.py
- backend/scout/vacancy_ingestion/vacancy_description_renderer.py
- backend/scout/vacancy_ingestion/adapters/ats_adapter_contracts.py
- backend/scout/employer_branding/logo_ai_clients.py
- backend/scout/employer_branding/logo_ai_verification.py
- backend/scout/employer_branding/logo_ai_image_assessment.py
- docs/CAREER-PAGE-CRAWLER-IMPLEMENTATION.md
- milestones/M1-EMPLOYER-DISCOVERY-AND-SOURCE-REGISTRY.md

## Remaining audit work

The full 630-entry dev tree (571 files, 59 directories) was retrieved with truncated=false. The active backend AI call paths, provider adapters, frontend discovery client, logo discovery/refresh path, Workday diagnostics, maintenance sanitizer, root quality scripts and architecture workflows were inspected. No frontend AI invocation was found. This code-path review does not cover historical branches or untracked local experiments. GitHub Actions Architecture Compliance passed for shared cache-contract commit `e22aa1fe57d893c8d4b49b6a8f029225dbb2ccf0`: 421 passed, 3 skipped, 1 warning; line-limit/naming checks, employer-branding regression tests, TypeScript typecheck and frontend build passed. Format Repository passed. Evidence-backed vacancy output validation was added afterwards and awaits CI. Live provider smoke tests and live PostgreSQL behavior remain unverified.
