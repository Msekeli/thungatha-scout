import { strict as assert } from "node:assert";
import { getLatestExtractionRunSummary } from "./latest-extraction-run-summary.ts";
import type { Employer, EmployerSource, ExtractionRun, Vacancy } from "../api";

const source = { id: "s1", employer_id: "e1" } as EmployerSource;
const employer = { id: "e1", name: "Example" } as Employer;
const vacancy = { first_seen_at: "2026-12-10T08:00:00Z" } as Vacancy;
const run = (finished_at: string, jobs_added: number): ExtractionRun => ({
  id: finished_at,
  source_id: "s1",
  outcome: "success",
  jobs_received: 0,
  jobs_inserted: 0,
  jobs_updated: 0,
  complete: true,
  finished_at,
  jobs_added,
  jobs_missing: 0,
});
const summary = (runs: ExtractionRun[], vacancies: Vacancy[] = [vacancy]) =>
  getLatestExtractionRunSummary([source], { s1: runs }, [employer], vacancies);

assert.equal(summary([run("2026-12-09T08:00:00Z", 163)]), null);
assert.equal(summary([run("2026-12-09T08:00:00Z", 163), run("2026-12-10T08:01:00Z", 2)])?.added, 2);
assert.equal(summary([run("2026-12-10T08:01:00Z", 2)], []), null);
assert.equal(summary([run("2026-12-10T07:59:00Z", 2)]), null);
