# Thungatha Scout

Thungatha Scout is an unattended employer-sourced vacancy ingestion and publishing system for Thungatha.

## Product workflow

The administrator manually adds companies already chosen for inclusion and registers their official careers/ATS URLs. Adding a company is the complete inclusion decision; every registered source is immediately included in extraction batches. Scout's extraction and post-extraction workflows have separate responsibilities. Recurring extraction currently runs from the existing manual button and inserts eligible new vacancies from registered sources. Post-extraction separately classifies the stored Scout vacancy population and applies mandatory AI cleaning to every eligible vacancy that requires cleaning. Publication remains governed by deterministic quality and geographic gates. Uncertain or incomplete records remain reviewable; routine vacancy-by-vacancy approval is not required.

Greenhouse remains the proven reference adapter. South African careers-page crawling and platform investigation now determine adapter priorities. Vacancy export scope: South Africa only; employers remain visible even when they have no qualifying vacancies. Scout is a private admin/operations system, not a public job-search frontend.

## Extraction and post-extraction boundaries

- Onboarding and initial extraction are established workflows and are not being replaced by recurring extraction.
- Recurring extraction uses saved source configuration, applies freshness and strict South African populated-place admission rules, and inserts new source/job identities only. It does not update existing vacancies or perform AI cleaning.
- Post-extraction works against stored Scout vacancies, including an initial deterministic backfill and later incremental processing. It applies the same geographic rule to legacy records, classifies freshness/duplicates, and sends every eligible vacancy requiring cleaning through AI.
- AI cleaning is cached by relevant normalized-content fingerprint and prompt/schema version. Unchanged successfully cleaned content is not sent again.
- Extraction and cleaning outcomes are independent. A cleaning failure does not undo extraction.
- The future recurring schedule is 06:00 and 18:00 Africa/Johannesburg, 12 hours apart. It remains inactive until hosting and explicit scheduler acceptance; it will call the same recurring-extraction workflow as the manual button. This schedule does not automatically define a post-extraction trigger.
- Whether successful AI cleaning is a hard publication prerequisite remains unresolved; deterministic publication gates remain authoritative.

## Current architecture

- **Frontend:** React + TypeScript + Vite, hosted on Vercel.
- **Backend:** FastAPI (Python) HTTP API with separately executable scheduled/background processing. Keep it provider-portable; hosting selection is deferred until local implementation and workload verification are complete.
- **Scout operational data:** dedicated Supabase PostgreSQL project.
- **Thungatha destination:** existing Thungatha Supabase PostgreSQL project.
- **Admin authentication:** Supabase Auth, restricted to one configured administrator email; public registration is disabled and the backend enforces the allowlist.
- **First deployment:** Vercel hosts the frontend and Heroku hosts the FastAPI backend. Use the existing manual extraction workflow; scheduling is deferred. Deploy with Heroku's Python build path; Docker is a later portability milestone.
- **Data boundary:** Scout retains raw operational, rejected, exception and extraction-history records. Only records passing deterministic publication gates are sent to Thungatha.

Do not use MongoDB or Azure Table Storage for the current v1 baseline. Do not share the operational database between Scout and Thungatha. The browser never receives privileged database credentials.

## Repository guidance

Read `CHATGPT-PROJECT-GUIDE.md`, `AGENTS.md`, `THUNGATHA-SCOUT-SOURCE-OF-TRUTH.md`, `IMPLEMENTATION-PLAN.md`, `TECHNICAL-APPROACH.md` and `CODING-STANDARDS.md` before substantial work. The latest dated decision record in the source of truth takes precedence over historical notes.

## Cost and deployment

The Azure for Students credit is exhausted. Do not upgrade it, provision Azure resources or create paid infrastructure without explicit approval and a cost estimate. Supabase Free is for development/low-volume evaluation only until inactivity, backup and production availability requirements are resolved.

See `TECHNICAL-APPROACH.md` for the current architecture and pipeline, and `IMPLEMENTATION-PLAN.md` for milestone status.

## Careers-page crawling and South African platform priorities

See [the crawler implementation plan](docs/CAREER-PAGE-CRAWLER-IMPLEMENTATION.md) for how Crawlee discovers official careers pages, fingerprints ATS platforms, routes known platforms to existing adapters and extracts public non-standard career pages through Scout's existing pipeline. Crawlee uses HTTP-first retrieval with Playwright as an evidence-driven fallback. Gemini and Groq provide optional, validated AI enrichment behind a replaceable provider interface; deterministic rules remain authoritative. The plan prioritises investigation of SAP SuccessFactors, Workday, Oracle Recruiting Cloud, Simplify.hr, eRecruit, BambooHR, Breezy HR and Workable based on South African employer leads. These remain candidates until live evidence is verified. Greenhouse, Lever and Teamtailor work is preserved.

## South African vacancy location eligibility

Scout uses vacancy-level geographic evidence, not employer location or general mentions of South Africa. A recognised South African town/city name is sufficient even when the employer omits the province and country. Country-only and province-only labels do not qualify; explicit remote vacancies and verified international locations are excluded. Unknown or ambiguous locations are not admitted. The initial local reference-data source is the GeoNames South Africa-only `ZA.zip` extract, filtered to relevant populated places and required aliases. The shared backend eligibility gate is implemented under REC-09 and is applied before vacancy persistence. The reference schema/import tooling is in place, but the official GeoNames source dataset still needs to be imported before end-to-end extraction can reliably resolve South African places.

## Location search proximity policy (decision: 8 December 2026)

- Vacancy eligibility and location search are separate concerns. The South African populated-place gate determines whether a vacancy may be ingested; proximity search only determines which already-eligible vacancies are returned for a location query.
- A location search uses the selected recognised place as its centre and a configurable proximity radius. The agreed default radius is **100 kilometres**.
- The 100 km radius is a search default, not a hardcoded eligibility rule. Keep it configurable so the product can change the default or allow a narrower/wider selection without changing ingestion rules.
- Include vacancies whose resolved place coordinates fall within the selected centre's radius. Do not include a separate place merely because it is commonly associated with the same metro or region.
- Preserve and display each vacancy's actual resolved place. A vacancy in Stellenbosch or Durbanville must not be relabelled as Cape Town; where included by distance, it remains identified by its own location.
- Use the locally stored geographic coordinates from the South African reference data. Do not add per-search or per-vacancy calls to the GeoNames service.
- This search policy does not relax the location eligibility rules, infer missing locations, or change the shared pre-persistence gate.
