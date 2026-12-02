# Repository Structure Review

**Branch:** dev  
**Reviewed:** 2 December 2026  
**Tree:** 630 entries (571 files, 59 directories); recursive Git tree retrieval reported truncated=false  
**Status:** Target structure reviewed; Stage 1 move completed; AI cache modules added within the approved AI domain

## Current structure assessment

The repository already has a clear top-level separation:

- Root: project instructions, source of truth, implementation plan, standards and tooling configuration.
- backend/: FastAPI application, PostgreSQL migrations, registries, diagnostics, maintenance commands and explicit test suites.
- frontend/: Vite/React application, API clients, shared contracts and feature-oriented UI.
- docs/: implementation/design documentation.
- milestones/: checkpoint evidence and acceptance status.
- scripts/: repository-wide naming and line-limit gates.
- .github/workflows/: architecture/quality checks and formatting.

The backend is separated by domain: ai, api, authentication, employer_branding, employer_sources, employers, maintenance, persistence, vacancies and vacancy_ingestion. Frontend code is grouped by feature: app-shell, app-state, company-management, employer-onboarding, employer-sources and job-management. Test paths use the required test-suites/unit-tests and test-suites/integration-tests layout.

No broad directory restructure is justified by the current evidence. Renaming established domain directories or moving diagnostics, maintenance, migrations, registries, test suites or frontend feature folders would create churn without improving ownership.

## Proposed target structure

Retain the existing top-level and domain-oriented structure. Keep the shared provider-neutral runtime in backend/scout/ai/:

- ai_request.py and ai_response.py: transport-neutral request/response contracts.
- ai_provider.py: provider protocol and capability helpers.
- ai_runtime.py: bounded execution, validation, fallback and metadata.
- provider_registry.py: provider selection/ordering.
- provider_adapters/: SDK/HTTP-specific implementations only.
- ai_cache.py: provider-neutral typed cache protocol and bounded in-memory adapter.
- ai_cache_keys.py: task, prompt/schema version and input/context cache identity.
- postgres_ai_cache.py: Scout PostgreSQL adapter for the existing AI cache table.

Keep feature prompts, schemas, and output transformations with their owning domain:

- Vacancy description prompt/schema/renderer and enrichment pipeline belong in backend/scout/vacancy_ingestion/.
- Logo assessment prompt/schema, SVG rasterisation and confidence policy belong in backend/scout/employer_branding/.
- No AI provider SDK calls belong in feature-domain modules.
- No AI frontend folder is required: the current UI has no direct model invocation and should continue to call the backend API only.

## Staged file-move map

| Stage | Current path                                     | Proposed path                                                      | Reason                                                                                                                                                                                                         | Required reference updates                                                                                |
| ----- | ------------------------------------------------ | ------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| 1     | backend/scout/ai/vacancy_description_provider.py | backend/scout/vacancy_ingestion/vacancy_description_ai_provider.py | This is a vacancy-specific wrapper around AIRequest/execute_ai_request, not a generic runtime or provider adapter. Keep generic runtime concerns in scout/ai and feature invocation beside vacancy enrichment. | Updated vacancy_ai_enrichment.py and documentation references; no test imports referenced the old module. |

No other file moves are proposed at this stage. The added cache contract and adapters are placed inside the existing AI domain because they are provider-independent infrastructure; employer-specific prompts and policy remain in employer_branding and vacancy_ingestion. Keep provider adapters in ai/provider_adapters, and retain existing diagnostic and maintenance paths.

## Compatibility and verification gates

Stage 1 was applied on dev as a focused sequence of commits:

1. Created the vacancy-owned wrapper at the target path with unchanged implementation.
2. Updated the sole application import in vacancy_ai_enrichment.py.
3. Deleted the old module path.
4. Updated the AI inventory and milestone evidence to use the new path.
5. Re-fetched the moved module and consumer from dev and confirmed the old path is absent from the current tree.

A local test runner is unavailable through the GitHub connection. Backend pytest, Ruff, line-limit and naming checks remain unexecuted; do not treat the move as runtime-verified.

Do not reorganize extraction-run API, persistence or frontend state as part of this file move. The durable run-control work has a separate design proposal in docs/EXTRACTION-RUN-OPERATIONS-DESIGN.md and must preserve existing source-level extraction endpoints.

## Repository quality gates observed

- scripts/check-file-line-limits.py scans backend, frontend/src and scripts; handwritten source files are limited to 100 physical lines, with documented technical exceptions.
- scripts/check-naming-conventions.py enforces descriptive names and Python snake_case / frontend kebab-case or PascalCase naming.
- .github/workflows/architecture-compliance.yml runs backend pytest, line-limit/naming checks, frontend branding tests, TypeScript typecheck and frontend build on dev/main push and pull requests.
- .github/workflows/format.yml automatically formats supported text files and Python code on dev pushes and commits formatting changes back to dev. Keep changes focused because the workflow may create a subsequent formatting commit.

## Review decision

The user approved Stage 1 on 2 December 2026. The single file move is complete on dev. The complete recursive tree was rechecked on 3 December (624 entries, 565 files, 59 directories); no additional path moves are justified by the current ownership boundaries. The shared AI cache contract and storage adapters were added under backend/scout/ai without moving existing feature modules. Proceed with extraction-run coordinator work only in its own checkpoint; do not combine it with cosmetic structure changes.
