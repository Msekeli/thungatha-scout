import { Button } from "@/components/ui/button";
import type { ExtractionBatch } from "../api";
import { ExtractionBatchSourceProgress } from "./ExtractionBatchSourceProgress";

type Props = {
  batch: ExtractionBatch | null;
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
const activeStates = ["queued", "running", "pause_requested", "paused", "cancel_requested"];

function elapsed(batch: ExtractionBatch): string {
  if (!batch.started_at) return "Not started";
  const end = batch.finished_at ? Date.parse(batch.finished_at) : Date.now();
  const seconds = Math.max(0, Math.floor((end - Date.parse(batch.started_at)) / 1000));
  return seconds < 60 ? `${seconds}s` : `${Math.floor(seconds / 60)}m ${seconds % 60}s`;
}

export function ExtractionBatchControls({
  batch,
  actionPending,
  onPause,
  onResume,
  onCancel,
}: Props) {
  if (!batch) return null;
  const progress = batch.source_count
    ? Math.round((batch.completed_sources / batch.source_count) * 100)
    : 100;
  const active = activeStates.includes(batch.state);
  const running =
    batch.source_progress?.filter((source) => source.status === "running").length ?? 0;
  const waiting =
    batch.source_progress?.filter((source) => source.status === "pending").length ?? 0;
  return (
    <section className="scout-company-card flex flex-col gap-3 p-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-sm font-semibold">Extraction batch · {labels[batch.state]}</p>
          <p className="text-xs text-muted-foreground">
            {batch.completed_sources}/{batch.source_count} complete · {batch.successful_sources}{" "}
            succeeded ·{batch.failed_sources} failed · {running} running · {waiting} waiting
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
        <span>Elapsed {elapsed(batch)}</span>
        <span>
          {progress}% · {batch.vacancies_added} added · {batch.vacancies_missing} missing
        </span>
      </div>
      <ExtractionBatchSourceProgress sources={batch.source_progress ?? []} />
      {batch.detail && <p className="text-xs text-destructive">{batch.detail}</p>}
      {batch.state === "interrupted" && (
        <p className="text-xs text-muted-foreground">
          The worker stopped unexpectedly. Start a new batch after checking the source history.
        </p>
      )}
    </section>
  );
}
