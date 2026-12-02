import { Button } from "@/components/ui/button";
import type { EmployerSource, ExtractionBatch } from "../api";

type Props = {
  batch: ExtractionBatch | null;
  sources: EmployerSource[];
  actionPending: string | null;
  onPause: () => void;
  onResume: () => void;
  onCancel: () => void;
};

const labels: Record<string, string> = {
  queued: "Queued",
  running: "Running",
  pause_requested: "Pausing",
  paused: "Paused",
  cancel_requested: "Cancelling",
  cancelled: "Cancelled",
  succeeded: "Completed",
  partial: "Partial",
  failed: "Failed",
  interrupted: "Interrupted",
};

export function ExtractionBatchControls({
  batch,
  sources,
  actionPending,
  onPause,
  onResume,
  onCancel,
}: Props) {
  if (!batch) return null;
  const source = sources.find((item) => item.id === batch.current_source_id);
  const progress = batch.source_count
    ? Math.round((batch.completed_sources / batch.source_count) * 100)
    : 100;
  const active = ["queued", "running", "pause_requested", "paused", "cancel_requested"].includes(
    batch.state,
  );
  return (
    <section className="scout-company-card flex flex-col gap-3 p-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-sm font-semibold">Extraction batch · {labels[batch.state]}</p>
          <p className="text-xs text-muted-foreground">
            {batch.completed_sources}/{batch.source_count} sources complete ·
            {batch.successful_sources} succeeded · {batch.failed_sources} failed
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {batch.state === "running" && (
            <Button size="sm" variant="outline" disabled={!!actionPending} onClick={onPause}>
              {actionPending === "pause" ? "Pausing…" : "Pause"}
            </Button>
          )}
          {batch.state === "paused" && (
            <Button size="sm" disabled={!!actionPending} onClick={onResume}>
              {actionPending === "resume" ? "Resuming…" : "Resume"}
            </Button>
          )}
          {active && batch.state !== "cancel_requested" && (
            <Button size="sm" variant="destructive" disabled={!!actionPending} onClick={onCancel}>
              {actionPending === "cancel" ? "Cancelling…" : "Cancel"}
            </Button>
          )}
        </div>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-muted">
        <div
          className="h-full rounded-full bg-primary transition-all"
          style={{ width: `${progress}%` }}
        />
      </div>
      <div className="flex flex-wrap justify-between gap-2 text-xs text-muted-foreground">
        <span>
          {source
            ? `Current source: ${source.source_url}`
            : (batch.current_stage ?? "Waiting for work")}
        </span>
        <span>
          {progress}% · {batch.vacancies_added} added · {batch.vacancies_missing} missing
        </span>
      </div>
      {batch.detail && <p className="text-xs text-destructive">{batch.detail}</p>}
      {batch.state === "interrupted" && (
        <p className="text-xs text-muted-foreground">
          The worker stopped unexpectedly. Start a new batch after checking the source history.
        </p>
      )}
    </section>
  );
}
