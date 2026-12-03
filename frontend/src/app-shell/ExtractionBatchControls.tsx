import { Activity, CircleDashed } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import type { ExtractionBatch } from "../api";

type Props = {
  batch: ExtractionBatch | null;
  sourceCount: number;
  loading: boolean;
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
};
const active = ["queued", "running", "pause_requested", "paused", "cancel_requested"];
function elapsed(batch: ExtractionBatch) {
  if (!batch.started_at) return "Not started";
  const end = batch.finished_at ? Date.parse(batch.finished_at) : Date.now();
  const seconds = Math.max(0, Math.floor((end - Date.parse(batch.started_at)) / 1000));
  return seconds < 60 ? seconds + "s" : Math.floor(seconds / 60) + "m " + (seconds % 60) + "s";
}
function ProgressRing({ value }: { value: number }) {
  const radius = 42;
  const circumference = 2 * Math.PI * radius;
  return (
    <div
      className="relative h-28 w-28 shrink-0"
      role="img"
      aria-label={value + "% of sources completed"}
    >
      <svg viewBox="0 0 100 100" className="h-full w-full -rotate-90">
        <circle
          cx="50"
          cy="50"
          r={radius}
          fill="none"
          stroke="currentColor"
          strokeWidth="8"
          className="text-muted/60"
        />
        <circle
          cx="50"
          cy="50"
          r={radius}
          fill="none"
          stroke="currentColor"
          strokeWidth="8"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={circumference * (1 - value / 100)}
          className="text-primary transition-[stroke-dashoffset] duration-700 ease-out"
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-2xl font-bold tabular-nums">{value}%</span>
        <span className="text-[10px] uppercase tracking-wide text-muted-foreground">Complete</span>
      </div>
    </div>
  );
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
  const current = batch && active.includes(batch.state) ? batch : null;
  if (!current)
    return (
      <section className="flex shrink-0 items-center gap-5 rounded-xl border bg-card p-4">
        <ProgressRing value={0} />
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
  const running = current.source_progress.filter((source) => source.status === "running");
  const waiting = current.source_progress.filter((source) => source.status === "pending").length;
  const percentage = current.source_count
    ? Math.round((current.completed_sources / current.source_count) * 100)
    : 0;
  return (
    <section className="flex shrink-0 flex-wrap items-center gap-5 rounded-xl border bg-card p-4">
      <ProgressRing value={percentage} />
      <div className="min-w-0 flex-1 space-y-2">
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="outline">{labels[current.state] ?? current.state}</Badge>
          {running.length > 0 && <Activity className="h-4 w-4 animate-pulse text-primary" />}
          <p className="font-semibold">
            {running.length
              ? running.map((x) => x.employer_name).join(", ")
              : current.state === "paused"
                ? "Extraction paused"
                : "Waiting for next source"}
          </p>
        </div>
        <p className="text-xs text-muted-foreground">
          {current.completed_sources} of {current.source_count} sources completed ·{" "}
          {elapsed(current)} elapsed
        </p>
        {current.current_stage && (
          <p className="text-xs text-muted-foreground">
            {current.current_stage.replaceAll("_", " ")}
          </p>
        )}
        <div className="grid grid-cols-2 gap-3 text-xs sm:grid-cols-4">
          {[
            ["Received", current.vacancies_received],
            ["New", current.vacancies_inserted],
            ["Duplicates", current.vacancies_unchanged],
            ["Too old", current.vacancies_excluded_freshness],
          ].map(([name, value]) => (
            <div key={name}>
              <p className="text-muted-foreground">{name}</p>
              <p className="font-semibold tabular-nums">{value}</p>
            </div>
          ))}
        </div>
        <p className="text-xs text-muted-foreground">
          {running.length} running · {waiting} waiting · {current.failed_sources} failed
        </p>
        {current.detail && <p className="text-xs text-destructive">{current.detail}</p>}
      </div>
      <div className="flex gap-2">
        {current.state === "running" && (
          <Button size="sm" variant="outline" disabled={!!actionPending} onClick={onPause}>
            {actionPending === "pause" ? "Pausing…" : "Pause"}
          </Button>
        )}
        {current.state === "paused" && (
          <Button size="sm" disabled={!!actionPending} onClick={onResume}>
            {actionPending === "resume" ? "Resuming…" : "Resume"}
          </Button>
        )}
        {current.state !== "cancel_requested" && (
          <Button size="sm" variant="destructive" disabled={!!actionPending} onClick={onCancel}>
            {actionPending === "cancel" ? "Cancelling…" : "Cancel"}
          </Button>
        )}
      </div>
    </section>
  );
}
