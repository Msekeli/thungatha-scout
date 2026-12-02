# Scout AI Usage Inventory

**Status:** Evidence snapshot — current code paths inspected on 3 December 2026  
**Scope:** Current backend implementation and workflows explicitly planned by the active milestone. This is not a claim that every proposed AI workflow is implemented.

## Current, code-verified AI capabilities

| Capability                         | Entry point                                                                                                    | Provider boundary                                                                             | Inputs and output                                                                                                                          | Deterministic owner and fallback                                                                                                                                                                                                                                              | Cache / status                                                                                                                                                                                 |
| ---------------------------------- | -------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Vacancy description structuring    | `scout.vacancy_ingestion.vacancy_ai_enrichment.enrich_description`                                             | `vacancy_description_ai_provider.request_sections` → `scout.ai.ai_runtime.execute_ai_request` | Source description and a versioned prompt; validated `VacancyDescriptionSections` with requirements, preferred qualifications and benefits | Original employer description remains authoritative. Disabled AI, provider/cache failure or invalid output retains the original description. Raw provider payload is persisted separately from the condensed description.                                                     | PostgreSQL `ai_enrichment_cache`; key currently hashes `PROMPT_VERSION + description`. Prompt version is stored separately. Schema version and provider/model are not part of the key.         |
| Employer logo candidate assessment | `scout.employer_branding.logo_ai_image_assessment.ai_accepts_image` → `logo_ai_verification.assess_logo_image` | `logo_ai_clients.assess_logo_with_ai` → `scout.ai.ai_runtime.execute_ai_request`              | Candidate image, MIME type and employer name; validated `LogoAssessment` (is_logo, confidence, reason)                                     | Deterministic logo discovery/scoring selects candidates. AI rejects non-logos or confidence below 0.82. If AI is disabled/unavailable or SVG rasterisation fails, the existing deterministic candidate is accepted with diagnostics; AI does not establish employer identity. | Process-local bounded dictionary (maximum 128 entries), keyed by employer, MIME type, image bytes and literal `logo-vision-v1` prompt version. Not shared across processes and not persistent. |

## Shared provider infrastructure

The following implementation is present under `backend/scout/ai/`:

- `AIRequest` and `AIResponse` define the provider-neutral request/response boundary, including optional structured schema, image input, usage, latency, fallback and retry metadata.
- `execute_ai_request` validates requests, selects configured providers, enforces bounded concurrency, retries classified transient errors, validates structured JSON with the requested Pydantic schema, and applies configured fallback.
- Provider adapters exist for Ollama, Gemini and Groq. Provider SDK/HTTP execution is isolated in those adapters.
- AI is disabled by default through `ai_enabled=False`. The master switch is enforced when resolving enabled providers.
- Provider calls log provider/model, latency, fallback use and retry count; prompts, images and credentials are not logged.

This inventory confirms the shared runtime path for the two capabilities above. It does not establish live provider connectivity, model quality or production readiness.

## Planned, experimental or not code-verified workflows

The active `SPECIAL-AI-RUN-OPERATIONS` milestone asks for explicit assessment of these workflows. The inspected current call sites do not establish an implemented AI capability for them:

| Workflow                                                   | Current evidence/status                                                                                                           | Required boundary if implemented                                                                                                                                                                         |
| ---------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Employer discovery and Cape Town local-employer research   | Planned/investigation workflow; no AI execution call site verified in the inspected application modules                           | AI may suggest candidate employers, careers URLs and evidence to investigate. Employer identity, local recruitment evidence and registration decisions remain evidence-based and human-controlled.       |
| Careers-page discovery and ATS/platform identification     | Deterministic crawler, URL inspection and adapter resolution are the current mechanisms; no AI call site verified                 | AI may assist with ambiguous classification only. URL validation, platform routing where deterministic evidence exists, source permission and source registration remain deterministic/admin-controlled. |
| Employer/source classification and verification assistance | Planned; no code-verified model call site found in the inspected feature modules                                                  | Suggestions must retain source evidence and uncertainty. AI cannot approve employers/sources or grant permission.                                                                                        |
| Vacancy extraction and normalization                       | Existing adapters and generic crawler provide deterministic retrieval/normalization; no separate AI extraction call site verified | AI may assist only with ambiguous fields. Source IDs, URLs, location evidence, deduplication and completeness remain deterministic.                                                                      |
| Vacancy description structuring                            | Implemented; see current capability table                                                                                         | Schema validation and source-description fallback remain mandatory.                                                                                                                                      |
| Vacancy classification                                     | Planned/not verified as an AI workflow                                                                                            | Must not change stable identity, lifecycle, location evidence or publication gates.                                                                                                                      |
| Employer logo assessment                                   | Implemented; see current capability table                                                                                         | AI is a candidate-quality check only; deterministic discovery and employer/source evidence remain authoritative.                                                                                         |

## Cache and contract gaps

1. Vacancy enrichment uses a database cache while logo assessment uses a process-local cache. There is no shared cache contract or shared cache-key builder.
2. Cache identity is inconsistent. Vacancy identity includes the prompt version and source description but does not explicitly include a schema version or provider/model policy. Logo identity uses a literal prompt version plus image/employer context but does not include a schema version or provider/model policy.
3. Logo cache entries disappear on process restart and are not shared across API workers. Vacancy cache entries persist in Scout's database.
4. The two capabilities cache different validated Pydantic result types. A shared cache must preserve task/schema identity and validate cached payloads against the current task schema before use; it must not return one task's result for another task.
5. Cache read/write failures must remain best-effort and must never prevent deterministic processing or raw vacancy persistence.

## Evidence limits

- This snapshot is based on the inspected `dev` files: shared AI request/runtime/provider registry/provider adapters, vacancy description preparation/contracts/provider/enrichment, employer branding logo assessment/verification, and the active milestone.
- No live Ollama, Gemini or Groq request was made.
- No model output quality evaluation was performed.
- No AI-assisted employer discovery, ATS discovery, source approval, vacancy classification or direct publishing capability is claimed.
- The repository-wide recursive AI-reference and dependency audit remains open. Update this inventory as additional call sites are verified; do not infer absence from an incomplete search.
