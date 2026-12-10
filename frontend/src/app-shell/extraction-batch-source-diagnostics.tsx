import type { ExtractionBatchSourceProgress } from "../api";

type RecordValue = Record<string, unknown>;
const record = (value: unknown): RecordValue =>
  value && typeof value === "object" && !Array.isArray(value) ? (value as RecordValue) : {};
const metric = (label: string, value: unknown) =>
  typeof value === "number" ? `${label} ${value.toLocaleString()}` : null;
const timestamp = (value: string | null) => (value ? new Date(value).toLocaleString() : "—");

export function ExtractionBatchSourceDiagnostics({
  source,
}: {
  source: ExtractionBatchSourceProgress;
}) {
  const diagnostics = record(source.diagnostics);
  const adapter = record(diagnostics.adapter);
  const persistence = record(diagnostics.persistence);
  const metrics = [
    metric("Pages", adapter.pages_fetched),
    metric("Provider total", adapter.reported_total),
    metric("Attempts", adapter.attempt_count),
    metric("Retries", adapter.retry_count),
    metric("Timeouts", adapter.timeout_count),
    metric("Skipped existing", persistence.skipped_existing),
    metric("Freshness excluded", persistence.freshness_excluded),
    metric("Location excluded", persistence.location_excluded),
    metric("Undated inserted", persistence.unknown_date_inserts),
  ].filter(Boolean);
  return (
    <div className="mt-1 space-y-0.5 text-[11px] text-muted-foreground">
      {source.current_stage && <p>Stage: {source.current_stage.replaceAll("_", " ")}</p>}
      <p>
        Started {timestamp(source.started_at)} · Finished {timestamp(source.finished_at)}
      </p>
      {["transient_failure", "rate_limited"].includes(source.status) && (
        <p>Retryable on the next run</p>
      )}
      {metrics.length > 0 && <p>{metrics.join(" · ")}</p>}
    </div>
  );
}
