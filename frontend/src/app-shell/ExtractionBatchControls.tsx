import { Activity, CircleDashed } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import type { ExtractionBatch } from "../api";
import { ExtractionBatchActionButtons } from "./ExtractionBatchActionButtons";
import { ExtractionBatchProgressRing } from "./ExtractionBatchProgressRing";

type Props = {
  batch: ExtractionBatch | null;
  sourceCount: number;
  loading: boolean;
  actionPending: string | null;
  onPause: () => void;
  onResume: () => void;
  onCancel: () => void;
};
const active = ["queued", "running", "pause_requested", "paused", "cancel_requested"];
const labels: Record<string, string> = {
  queued: "Queued",
  running: "Running",
  pause_requested: "Pausing",
  paused: "Paused",
  cancel_requested: "Cancelling",
  cancelled: "Cancelled",
  succeeded: "Completed",
  partial: "Completed with issues",
  failed: "Failed",
  interrupted: "Interrupted",
};
function elapsed(batch: ExtractionBatch) {
  if (!batch.started_at) return "Not started";
  const end = batch.finished_at ? Date.parse(batch.finished_at) : Date.now();
  const seconds = Math.max(0, Math.floor((end - Date.parse(batch.started_at)) / 1000));
  return seconds < 60 ? seconds + "s" : Math.floor(seconds / 60) + "m " + (seconds % 60) + "s";
}
export function ExtractionBatchControls({
  batch,
  sourceCount,
  loading,
  actionPending,
  onPause,
  onResume,
  onCancel,
}: Props) {
  if (!batch)
    return (
      <section className="flex shrink-0 items-center gap-5 rounded-xl border bg-card p-4">
        <ExtractionBatchProgressRing value={0} />
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <CircleDashed className="h-4 w-4 text-muted-foreground" />
            <p className="font-semibold">
              {loading ? "Checking extraction status…" : "Ready to extract"}
            </p>
          </div>
          <p className="mt-1 text-sm text-muted-foreground">
            {loading
              ? "Restoring the latest run before enabling extraction controls."
              : sourceCount +
                " configured sources are ready. Start an extraction to see live company activity and progress."}
          </p>
        </div>
      </section>
    );
  const isActive = active.includes(batch.state);
  const running = batch.source_progress.filter((source) => source.status === "running");
  const waiting = batch.source_progress.filter((source) => source.status === "pending").length;
  const percentage = batch.source_count
    ? Math.round((batch.completed_sources / batch.source_count) * 100)
    : 0;
  return (
    <section className="flex shrink-0 flex-wrap items-center gap-5 rounded-xl border bg-card p-4">
      <ExtractionBatchProgressRing value={percentage} />
      <div className="min-w-0 flex-1 space-y-2">
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="outline">{labels[batch.state] ?? batch.state}</Badge>
          {isActive && running.length > 0 && (
            <Activity className="h-4 w-4 animate-pulse text-primary" />
          )}
          <p className="font-semibold">
            {running.length
              ? running.map((x) => x.employer_name).join(", ")
              : batch.state === "paused"
                ? "Extraction paused"
                : batch.state === "cancel_requested"
                  ? "Stopping extraction"
                  : isActive
                    ? "Waiting for next source"
                    : "Final extraction results"}
          </p>
        </div>
        <p className="text-xs text-muted-foreground">
          {batch.started_at
            ? new Date(batch.started_at).toLocaleString()
            : "Start time unavailable"}
          {" · "}
          {batch.completed_sources} of {batch.source_count} companies completed · {elapsed(batch)}{" "}
          elapsed
        </p>
        {batch.current_stage && isActive && (
          <p className="text-xs text-muted-foreground">
            {batch.current_stage.replaceAll("_", " ")}
          </p>
        )}
        <div className="grid grid-cols-2 gap-3 text-xs sm:grid-cols-4">
          {[
            ["Received", batch.vacancies_received],
            ["New", batch.vacancies_inserted],
            ["Duplicates", batch.vacancies_unchanged],
            ["Too old", batch.vacancies_excluded_freshness],
          ].map(([name, value]) => (
            <div key={name}>
              <p className="text-muted-foreground">{name}</p>
              <p className="font-semibold tabular-nums">{value}</p>
            </div>
          ))}
        </div>
        <p className="text-xs text-muted-foreground">
          {running.length} running · {waiting} not started · {batch.failed_sources} failed
        </p>
        {batch.detail && <p className="text-xs text-destructive">{batch.detail}</p>}
      </div>
      {isActive && (
        <ExtractionBatchActionButtons
          state={batch.state}
          pending={actionPending}
          onPause={onPause}
          onResume={onResume}
          onCancel={onCancel}
        />
      )}
    </section>
  );
}
