import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { Badge } from "@/components/ui/badge";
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
  partial: "Partially completed",
  failed: "Failed",
  interrupted: "Interrupted",
};
const active = ["queued", "running", "pause_requested", "paused", "cancel_requested"];
function elapsed(batch: ExtractionBatch) {
  if (!batch.started_at) return "Not started";
  const end = batch.finished_at ? Date.parse(batch.finished_at) : Date.now();
  const seconds = Math.max(0, Math.floor((end - Date.parse(batch.started_at)) / 1000));
  return seconds < 60 ? seconds + "s" : Math.floor(seconds / 60) + "m " + (seconds % 60) + "s";
}

export function ExtractionBatchControls({
  batch,
  actionPending,
  onPause,
  onResume,
  onCancel,
}: Props) {
  if (!batch) return null;
  const running = batch.source_progress.filter((source) => source.status === "running").length;
  const waiting = batch.source_progress.filter((source) => source.status === "pending").length;
  const terminal = !active.includes(batch.state);
  return (
    <section className="rounded-xl border bg-card p-4 text-card-foreground shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="font-semibold">Current extraction</h3>
            <Badge variant={batch.state === "failed" ? "destructive" : "secondary"}>
              {labels[batch.state]}
            </Badge>
          </div>
          <p className="text-sm text-muted-foreground">
            {batch.completed_sources} of {batch.source_count} sources completed ·{" "}
            {batch.successful_sources} successful · {batch.failed_sources} need attention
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
          {active.includes(batch.state) && batch.state !== "cancel_requested" && (
            <Button size="sm" variant="destructive" disabled={!!actionPending} onClick={onCancel}>
              {actionPending === "cancel" ? "Cancelling…" : "Cancel run"}
            </Button>
          )}
        </div>
      </div>
      <div className="mt-4 space-y-2">
        <Progress
          value={batch.completed_sources}
          max={Math.max(batch.source_count, 1)}
          aria-label="Sources completed"
        />
        <div className="flex flex-wrap justify-between gap-2 text-xs text-muted-foreground">
          <span>
            {batch.completed_sources} completed of {batch.source_count}
          </span>
          <span>
            {running} running · {waiting} waiting · {elapsed(batch)} elapsed
          </span>
        </div>
      </div>
      <div className="mt-4 grid grid-cols-2 gap-3 border-y py-3 text-sm sm:grid-cols-4">
        <div>
          <p className="text-muted-foreground">New vacancies</p>
          <p className="text-lg font-semibold tabular-nums">{batch.vacancies_inserted}</p>
        </div>
        <div>
          <p className="text-muted-foreground">Duplicates skipped</p>
          <p className="text-lg font-semibold tabular-nums">{batch.vacancies_unchanged}</p>
        </div>
        <div>
          <p className="text-muted-foreground">Outside freshness</p>
          <p className="text-lg font-semibold tabular-nums">{batch.vacancies_excluded_freshness}</p>
        </div>
        <div>
          <p className="text-muted-foreground">Received</p>
          <p className="text-lg font-semibold tabular-nums">{batch.vacancies_received}</p>
        </div>
      </div>
      <div className="mt-4">
        <ExtractionBatchSourceProgress sources={batch.source_progress} />
      </div>
      {batch.detail && <p className="mt-3 text-sm text-destructive">{batch.detail}</p>}
      {terminal && batch.state === "interrupted" && (
        <p className="mt-3 text-sm text-muted-foreground">
          The worker stopped unexpectedly. Check source results before starting another run.
        </p>
      )}
    </section>
  );
}
