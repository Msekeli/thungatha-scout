import type { ExtractionBatch } from "../api";

const cell = (value: unknown) => {
  const text = String(value ?? "");
  const safe = /^[=+@-]/.test(text) ? "'" + text : text;
  return '"' + safe.replaceAll('"', '""') + '"';
};
export function downloadExtractionBatchCsv(batch: ExtractionBatch) {
  const columns = [
    "record_type",
    "run_id",
    "run_status",
    "started_at",
    "finished_at",
    "source_count",
    "successful_sources",
    "failed_sources",
    "company",
    "adapter",
    "source_url",
    "source_status",
    "received",
    "new",
    "updated",
    "duplicates",
    "freshness_excluded",
    "detail",
  ];
  const summary = [
    "RUN",
    batch.id,
    batch.state,
    batch.started_at,
    batch.finished_at,
    batch.source_count,
    batch.successful_sources,
    batch.failed_sources,
    "",
    "",
    "",
    "",
    batch.vacancies_received,
    batch.vacancies_inserted,
    batch.vacancies_updated,
    batch.vacancies_unchanged,
    batch.vacancies_excluded_freshness,
    batch.detail,
  ];
  const sources = batch.source_progress.map((source) => [
    "SOURCE",
    batch.id,
    batch.state,
    batch.started_at,
    batch.finished_at,
    batch.source_count,
    batch.successful_sources,
    batch.failed_sources,
    source.employer_name,
    source.adapter_key,
    source.source_url,
    source.status,
    source.jobs_received,
    source.jobs_inserted,
    source.jobs_updated,
    source.jobs_unchanged,
    source.jobs_excluded_freshness,
    source.detail,
  ]);
  const csv = [columns, summary, ...sources].map((row) => row.map(cell).join(",")).join("\r\n");
  const url = URL.createObjectURL(new Blob(["\uFEFF", csv], { type: "text/csv;charset=utf-8" }));
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = "scout-extraction-" + batch.id + ".csv";
  anchor.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}
