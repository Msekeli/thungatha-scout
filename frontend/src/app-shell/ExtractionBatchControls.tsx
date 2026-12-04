import { Activity, CircleDashed, Play } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import type { ExtractionBatch } from "../api";
import { ExtractionBatchActionButtons } from "./ExtractionBatchActionButtons";
import { ExtractionBatchProgressRing } from "./ExtractionBatchProgressRing";

type Props = {
  batch: ExtractionBatch | null;
  sourceCount: number;
  loading: boolean;
  running: boolean;
  actionPending: string | null;
  onStart: () => void;
  onPause: () => void;
  onResume: () => void;
  onCancel: () => void;
};
const activeStates = ["queued", "running", "pause_requested", "paused", "cancel_requested"];
const failedStates = [
  "transient_failure", "persistence_failure", "blocked", "rate_limited",
  "not_found", "failed", "interrupted",
];
const labels: Record<string, string> = {
  queued: "Queued", running: "Running", pause_requested: "Pausing",
  paused: "Paused", cancel_requested: "Cancelling", cancelled: "Cancelled",
  succeeded: "Completed", partial: "Completed with issues", failed: "Failed",
  interrupted: "Interrupted",
};
function elapsed(batch: ExtractionBatch) {
  if (!batch.started_at) return "Start time unavailable";
  const end = batch.finished_at ? Date.parse(batch.finished_at) : Date.now();
  const seconds = Math.max(0, Math.floor((end - Date.parse(batch.started_at)) / 1000));
  return seconds < 60 ? seconds + "s" : Math.floor(seconds / 60) + "m " + (seconds % 60) + "s";
}
export function ExtractionBatchControls(props: Props) {
  const {
    batch, sourceCount, loading, running, actionPending,
    onStart, onPause, onResume, onCancel,
  } = props;
  const isActive = Boolean(batch && activeStates.includes(batch.state));
  const progress = batch?.source_progress ?? [];
  const succeeded = progress.filter((source) => source.status === "succeeded").length;
  const failed = progress.filter((source) => failedStates.includes(source.status)).length;
  const waiting = progress.filter((source) => source.status === "pending").length;
  const inProgress = progress.filter((source) => source.status === "running").length;
  const total = batch?.source_count ?? sourceCount;
  const finished = succeeded + failed;
  const percentage = total ? Math.round((finished / total) * 100) : 0;
  const state = batch?.state ?? "ready";
  return (
    <section className="flex shrink-0 flex-wrap items-center gap-5 rounded-xl border bg-card p-4">
      <ExtractionBatchProgressRing value={percentage} />
      <div className="min-w-0 flex-1 space-y-2">
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="outline">{labels[state] ?? (batch ? state : "Ready")}</Badge>
          {isActive && inProgress > 0 && (
            <Activity className="h-4 w-4 animate-pulse text-primary" />
          )}
          <p className="font-semibold">
            {!batch ? "Ready to extract" : inProgress
              ? progress.filter((source) => source.status === "running")
                  .map((source) => source.employer_name).join(", ")
              : batch.state === "paused" ? "Extraction paused"
              : isActive ? "Waiting for next source" : "Final extraction results"}
          </p>
        </div>
        <p className="text-xs text-muted-foreground">
          {batch?.started_at ? new Date(batch.started_at).toLocaleString() : "No run started"}
          {batch && <> · {finished} of {total} sources finished · {elapsed(batch)}</>}
        </p>
        <div className="flex flex-wrap gap-x-5 gap-y-1 text-xs">
          <span><strong>{total}</strong> total</span>
          <span><strong>{succeeded}</strong> succeeded</span>
          <span><strong>{failed}</strong> failed</span>
          <span><strong>{waiting}</strong> waiting</span>
          <span><strong>{inProgress}</strong> running</span>
        </div>
        {batch?.current_stage && isActive && (
          <p className="text-xs text-muted-foreground">
            {batch.current_stage.replaceAll("_", " ")}
          </p>
        )}
        {batch?.detail && <p className="text-xs text-destructive">{batch.detail}</p>}
        {!batch && (
          <p className="text-xs text-muted-foreground">
            {loading ? "Restoring the latest run…" : sourceCount + " configured sources ready"}
          </p>
        )}
      </div>
      <div className="flex shrink-0 items-center gap-2">
        {!isActive ? (
          <Button onClick={onStart} disabled={running || loading || actionPending === "start" || !sourceCount}>
            <Play className="mr-2 h-4 w-4" />
            {actionPending === "start" ? "Starting…" : batch ? "Start new extraction" : "Start extraction"}
          </Button>
        ) : (
          <ExtractionBatchActionButtons
            state={batch!.state}
            pending={actionPending}
            onPause={onPause}
            onResume={onResume}
            onCancel={onCancel}
          />
        )}
        {!batch && loading && <CircleDashed className="h-4 w-4 animate-spin text-muted-foreground" />}
      </div>
    </section>
  );
}
