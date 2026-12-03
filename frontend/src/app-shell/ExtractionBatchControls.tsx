import { Activity } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { Badge } from "@/components/ui/badge";
import type { ExtractionBatch } from "../api";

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
  if (!batch)
    return (
      <div className="shrink-0 rounded-xl border bg-card px-4 py-3 text-sm text-muted-foreground">
        No extraction run yet. Start an extraction to see live activity.
      </div>
    );
  const running = batch.source_progress.filter((source) => source.status === "running");
  const waiting = batch.source_progress.filter((source) => source.status === "pending").length;
  const terminal = !active.includes(batch.state);
  return (
    <section className="shrink-0 rounded-xl border bg-card p-3">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex min-w-0 items-center gap-2">
          <Badge variant="outline">{labels[batch.state]}</Badge>
          {running.length > 0 ? <Activity className="h-4 w-4 animate-pulse text-primary" /> : null}
          <div className="min-w-0">
            <p className="truncate text-sm font-semibold">
              {running.length
                ? running.map((x) => x.employer_name).join(", ")
                : terminal
                  ? "Extraction stopped"
                  : "Waiting for a source"}
            </p>
            <p className="text-xs text-muted-foreground">
              {batch.completed_sources}/{batch.source_count} sources · {elapsed(batch)} elapsed
            </p>
            {batch.current_stage && (
              <p className="text-xs text-muted-foreground">
                {batch.current_stage.replaceAll("_", " ")}
              </p>
            )}
          </div>
        </div>
        <div className="flex gap-2">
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
      <Progress
        value={batch.completed_sources}
        max={Math.max(batch.source_count, 1)}
        className="mt-3"
      />
      <div className="mt-2 grid grid-cols-2 gap-2 text-xs sm:grid-cols-4">
        {[
          ["Received", batch.vacancies_received],
          ["New", batch.vacancies_inserted],
          ["Duplicates", batch.vacancies_unchanged],
          ["Freshness excluded", batch.vacancies_excluded_freshness],
        ].map(([name, value]) => (
          <div key={name}>
            <p className="text-muted-foreground">{name}</p>
            <p className="font-semibold tabular-nums">{value}</p>
          </div>
        ))}
        <p className="col-span-2 text-right text-muted-foreground sm:col-span-4">
          {running.length} running · {waiting} waiting · {batch.failed_sources} failed
        </p>
      </div>
      {batch.detail && <p className="mt-2 text-xs text-destructive">{batch.detail}</p>}
    </section>
  );
}
