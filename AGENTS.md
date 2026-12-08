# Instructions for AI Coding Agents

These instructions apply to Antigravity, OpenAI Codex, GitHub Copilot and other coding assistants working in this repository.

## Authority and reading order

Before making changes, read:

1. `THUNGATHA-SCOUT-SOURCE-OF-TRUTH.md` — established decisions and historical evidence.
2. `IMPLEMENTATION-PLAN.md` — current milestone roadmap and status.
3. The active milestone document under `milestones/`.
4. Relevant code, tests, configuration and reports.
5. `AI-WORKING-GUIDE.md` and `CODING-STANDARDS.md`.

The source-of-truth document must not be overwritten or silently reconciled with new assumptions. If the live code disagrees with documentation, inspect the code/tests and report the discrepancy.

## Required working method

1. State the current milestone/checkpoint and its goal before implementation.
2. Inspect relevant files and the working tree first.
3. Make the smallest change that meets the agreed checkpoint.
4. Preserve existing experimental Greenhouse work, historical reports, company data and user changes.
5. Add or update tests for changed behavior.
6. Keep every handwritten source-code file across the entire repository (backend Python modules, persistence repositories, API routes, adapters, frontend TypeScript/TSX components, hooks, API services, and stylesheets) at 100 physical lines or fewer. The automated line-limit check (`python3 scripts/check-file-line-limits.py`) and naming check (`python3 scripts/check-naming-conventions.py`) are mandatory quality gates. Do not evade them by minifying code; split by cohesive responsibility. Only documented technical exceptions (e.g. `main.tsx`, generated shadcn primitives) are permitted.
7. Run the relevant tests and quality checks. Never claim a command passed unless it was actually run.
8. Report changed files, commands/results, evidence, unresolved issues and the next action.
9. Update checkpoint progress records only with verified facts.
10. Stop for user review when a checkpoint requires an explicit product, architecture, security or cost decision.

## Decision and logic sanity check — mandatory

Before implementing rules involving dates, precedence, fallback, eligibility, thresholds or state transitions:

- Translate the requirement into a short decision sequence or truth table before coding.
- Test it against concrete examples, including boundary cases and cases where optional source fields are absent.
- Check whether the result makes sense for the user's stated purpose. A field described as primary does not automatically override every other field in every circumstance; preserve conditional wording.
- Compare the interpretation with the latest source-of-truth decision and active milestone. If they conflict, identify the conflict and ask the user which rule governs. Do not silently choose one.
- If a rule is ambiguous or the examples expose a surprising result, stop and ask one focused question before implementation.
- Keep the agreed examples in tests and document the rule in the source of truth and relevant milestone.

## Non-negotiable product rules

- Scout supplies trusted employer-sourced vacancies to Thungatha; it is not a public job-search frontend.
- The employer's official careers publication is the source authority. An ATS is an access mechanism, not proof of employer identity by itself.
- Vacancy-ingestion geography follows the latest dated decision in `THUNGATHA-SCOUT-SOURCE-OF-TRUTH.md`: a vacancy must resolve to a recognised South African populated place; country/province-only, remote, international, missing and ambiguous locations do not qualify. Do not restore the superseded Cape Town-only rule.
- Company discovery includes all industries and company sizes; do not apply job-title filters during discovery.
- Preserve unresolved identity, source classification and location states rather than guessing.
- Search failure must not be reported as a successful search with zero results.
- Only deliberately registered companies exist in Scout. Adding a company is the complete inclusion decision; all its registered sources are immediately included in extraction batches. There are no employer approval, source verification, permission or activation states or gates. Company management has no approve/reject/archive action; deletion is the only company-management action. Source health is diagnostic only.
- Do not bypass authentication, access controls, robots/terms restrictions or source quotas.
- Do not overwrite `backend/data/companies.csv` or historical reports without an explicitly reviewed migration/change.
- Publishing must be validated and idempotent; only vacancies passing deterministic quality and geographic rules may reach Thungatha.
- Avoid adding infrastructure or dependencies without a demonstrated requirement and user review.

## Directory and file naming — mandatory for every contributor and AI tool

This is a repository-wide rule for developers and AI coding agents, including Antigravity, Codex and Copilot. Follow it before creating, moving or renaming any directory or file. `CODING-STANDARDS.md` contains the detailed examples; this section is the mandatory workflow.

- Names must tell a reader what the directory or file is responsible for. A reader must not need to open it or inspect sibling names to guess its purpose.
- Prefer precise, descriptive names made from the fewest words that fully express the responsibility. Do not default to short generic labels. One-word names are allowed only when no clear descriptive alternative exists or a tool/framework mandates the exact name.
- Use kebab-case for ordinary directory names and non-Python filenames. Use snake_case for Python modules and importable package directories because Python imports require it. Preserve exact framework/tool-required names only when the tool actually requires them.
- Do not create vague labels such as `unit`, `integration`, `common`, `shared`, `misc`, `helpers`, `utils`, `lib`, `temp`, `api`, `types` or `data` when a more precise name is possible.
- Test categories must be explicit: use `test-suites/unit-tests/`, `test-suites/integration-tests/`, and `test-suites/contract-tests/` when those categories exist. Never create `tests/unit/` or `tests/integration/`.
- Python test filenames follow Python discovery conventions (for example, `test_employer_discovery.py`); their names must still identify the behavior under test.
- Before creating a file or directory, inspect the current tree and relevant tooling. Check for an existing owner of the responsibility, avoid duplicate/nested names that repeat the parent, and confirm the proposed name is accurate.
- Before renaming an existing path, search all imports, references, configuration, test discovery and CI workflows. Update every reference in the same change and run the affected checks. Do not rename framework-required paths casually.
- Do not create empty placeholder directories for speculative future features. Create a directory when its responsibility and near-term contents are understood.
- If the right name or responsibility is unclear, stop and ask rather than inventing a folder. Explain the proposed name and what belongs inside it.
- When reviewing existing names, distinguish a required convention from a vague scaffold placeholder. Do not rename a folder merely to satisfy a mechanical word-count rule.

## File and registry responsibilities

- Every file must have one clearly defined primary responsibility. Do not combine unrelated concerns merely to reduce the number of files.
- File names must describe that responsibility clearly and specifically. Split independently maintained concepts when necessary, but avoid unnecessary fragmentation and excessively long names.
- The adapter definitions belong in `backend/registry/ats-adapter-registry.json`. This file describes adapter identity, implementation status, retrieval method, capabilities, configuration requirements and adapter-level constraints.
- Employer/source mappings belong in `backend/registry/employer-source-registry.json`. This file describes organizations, official careers entry points, source-to-employer mappings and adapter configuration.
- Do not put employer-specific board identifiers or employer/source mapping data in the adapter registry. Do not put generic adapter capabilities in individual employer records.
- Before implementing or changing an adapter, inspect the adapter registry and relevant employer/source mappings. Do not hardcode employer-specific configuration in adapter code.
- Treat registry entries as data requiring validation. A registry entry or populated field is not, by itself, proof of adapter implementation readiness or vacancy relevance.

## Security and cost

- Never commit secrets, credentials, tokens, private keys or real environment files.
- Never expose backend secrets or Supabase service-role credentials to frontend code.
- Validate all external and AI-generated data before persistence.
- Use bounded timeouts, retries, batch sizes, browser runs and AI calls.
- Do not provision paid resources or trigger costly recurring workloads without approval.
- Log enough for diagnosis, but do not log secrets or unnecessary personal data.

## Documentation discipline

- Keep implementation details in code and the appropriate milestone records.
- Record decisions with rationale and evidence; do not turn a hypothesis into a decision.
- Do not mark a checkpoint Accepted without tests/evidence and explicit user acceptance.
- Do not generate a new competing source-of-truth document.
- Do not reformat or rewrite unrelated files.
- If a task is ambiguous, ask a focused question before making a consequential assumption.

## Completion response

At the end of a task, provide:

- **Checkpoint:** identifier and status.
- **Changes:** files and behavior changed.
- **Verification:** exact commands and observed results.
- **Evidence/gaps:** what remains unverified.
- **Next action:** one clear recommendation.
- **Review needed:** the explicit decision or acceptance requested from the user.


## Location search proximity policy (decision: 8 December 2026)

- Vacancy eligibility and location search are separate concerns. The South African populated-place gate determines whether a vacancy may be ingested; proximity search only determines which already-eligible vacancies are returned for a location query.
- A location search uses the selected recognised place as its centre and a configurable proximity radius. The agreed default radius is **100 kilometres**.
- The 100 km radius is a search default, not a hardcoded eligibility rule. Keep it configurable so the product can change the default or allow a narrower/wider selection without changing ingestion rules.
- Include vacancies whose resolved place coordinates fall within the selected centre's radius. Do not include a separate place merely because it is commonly associated with the same metro or region.
- Preserve and display each vacancy's actual resolved place. A vacancy in Stellenbosch or Durbanville must not be relabelled as Cape Town; where included by distance, it remains identified by its own location.
- Use the locally stored geographic coordinates from the South African reference data. Do not add per-search or per-vacancy calls to the GeoNames service.
- This search policy does not relax the location eligibility rules, infer missing locations, or change the shared pre-persistence gate.
