import { useEffect, useState } from "react";
import { Download, FileText } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { scoutApi } from "../api";
import type { ExtractionBatch } from "../api";

const terminal = (state: string) =>
  !["queued", "running", "pause_requested", "paused", "cancel_requested"].includes(state);
const cell = (value: unknown) => {
  const text = String(value ?? "");
  const safe = /^[=+@-]/.test(text) ? "'" + text : text;
  return '"' + safe.replaceAll('"', '""') + '"';
};
function download(batch: ExtractionBatch) {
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
export function ExtractionBatchReportHistory({ refreshKey }: { refreshKey: string }) {
  const [batches, setBatches] = useState<ExtractionBatch[]>([]);
  const [error, setError] = useState("");
  useEffect(() => {
    let mounted = true;
    scoutApi
      .listExtractionBatches()
      .then((items) => {
        if (mounted) setBatches(items);
      })
      .catch(() => {
        if (mounted) setError("Could not load extraction history.");
      });
    return () => {
      mounted = false;
    };
  }, [refreshKey]);
  const completed = batches.filter((batch) => terminal(batch.state));
  return (
    <section className="min-h-0 space-y-3 rounded-xl border bg-card p-4">
      <div className="flex items-center justify-between gap-2">
        <div>
          <h3 className="font-semibold">Run History</h3>
          <p className="text-xs text-muted-foreground">
            Previous extraction batches and their downloadable CSV reports
          </p>
        </div>
        <Badge variant="outline">{completed.length} saved runs</Badge>
      </div>
      {error && <p className="text-sm text-destructive">{error}</p>}
      {completed.map((batch) => (
        <div
          key={batch.id}
          className="flex flex-wrap items-center justify-between gap-3 border-t pt-3"
        >
          <div className="min-w-0">
            <p className="truncate text-sm font-medium">
              {batch.started_at ? new Date(batch.started_at).toLocaleString() : batch.id}
            </p>
            <p className="text-xs text-muted-foreground">
              {batch.state} · {batch.successful_sources}/{batch.source_count} successful ·{" "}
              {batch.failed_sources} failed · {batch.vacancies_inserted} new vacancies
            </p>
          </div>
          <Button size="sm" variant="outline" onClick={() => download(batch)}>
            <Download className="mr-2 h-4 w-4" />
            Download CSV
          </Button>
        </div>
      ))}
      {!error && !completed.length && (
        <div className="py-10 text-center text-sm text-muted-foreground">
          <FileText className="mx-auto mb-2 h-6 w-6" />
          Completed or cancelled runs will appear here.
        </div>
      )}
    </section>
  );
}
