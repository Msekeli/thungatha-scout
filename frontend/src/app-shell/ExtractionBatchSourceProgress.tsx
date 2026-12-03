import { Activity } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import type { ExtractionBatchSourceProgress as SourceProgress } from "../api";

const labels: Record<string, string> = {
  pending: "Waiting",
  running: "Extracting now",
  succeeded: "Succeeded",
  transient_failure: "Temporary failure",
  persistence_failure: "Could not save",
  blocked: "Blocked",
  rate_limited: "Rate limited",
  not_found: "Source not found",
  cancelled: "Cancelled",
  interrupted: "Interrupted",
};
const failed = [
  "transient_failure",
  "persistence_failure",
  "blocked",
  "rate_limited",
  "not_found",
  "failed",
  "interrupted",
];
function elapsed(source: SourceProgress) {
  if (!source.started_at) return "Not started";
  const end = source.finished_at ? Date.parse(source.finished_at) : Date.now();
  const seconds = Math.max(0, Math.floor((end - Date.parse(source.started_at)) / 1000));
  return seconds < 60 ? seconds + "s" : Math.floor(seconds / 60) + "m " + (seconds % 60) + "s";
}
export function ExtractionBatchSourceProgress({ sources }: { sources: SourceProgress[] }) {
  const running = sources.filter((source) => source.status === "running").length;
  const pending = sources.filter((source) => source.status === "pending").length;
  return (
    <section className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h4 className="text-sm font-semibold">Company activity</h4>
        <p className="text-xs text-muted-foreground">
          {running} running · {pending} waiting
        </p>
      </div>
      <div className="max-h-80 divide-y overflow-y-auto rounded-lg border">
        {sources.map((source) => {
          const isFailed = failed.includes(source.status);
          const isRunning = source.status === "running";
          return (
            <div
              key={source.source_id}
              className={`flex flex-wrap items-start justify-between gap-3 px-3 py-3 ${isRunning ? "bg-primary/5" : ""}`}
            >
              <div className="min-w-0 flex-1 space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  {isRunning && <Activity className="h-4 w-4 animate-pulse text-primary" />}
                  <p className="truncate text-sm font-medium">{source.employer_name}</p>
                  <Badge variant={isFailed ? "destructive" : isRunning ? "default" : "secondary"}>
                    {labels[source.status] ?? source.status.replaceAll("_", " ")}
                  </Badge>
                </div>
                <p className="truncate text-xs text-muted-foreground">
                  {source.adapter_key} · {source.source_url}
                </p>
                {source.detail && (
                  <p className="break-words text-xs text-destructive">{source.detail}</p>
                )}
              </div>
              <div className="grid shrink-0 grid-cols-2 gap-x-4 gap-y-1 text-right text-xs text-muted-foreground sm:grid-cols-3">
                <span>{elapsed(source)}</span>
                <span>{source.jobs_received ?? 0} received</span>
                <span>{source.jobs_inserted ?? 0} new</span>
                <span>{source.jobs_unchanged ?? 0} duplicates</span>
                <span>{source.jobs_excluded_freshness ?? 0} too old</span>
                <span>{source.jobs_updated ?? 0} updated</span>
              </div>
            </div>
          );
        })}
        {!sources.length && (
          <p className="px-3 py-6 text-sm text-muted-foreground">
            No source activity has been recorded.
          </p>
        )}
      </div>
    </section>
  );
}
