import type { ExtractionBatchSourceProgress as SourceProgress } from "../api";

const labels: Record<string, string> = {
  pending: "Waiting",
  running: "In progress",
  succeeded: "Succeeded",
  transient_failure: "Temporary failure",
  persistence_failure: "Save failed",
  blocked: "Blocked",
  rate_limited: "Rate limited",
  not_found: "Not found",
};

function elapsed(source: SourceProgress): string {
  if (!source.started_at) return "Not started";
  const end = source.finished_at ? Date.parse(source.finished_at) : Date.now();
  const seconds = Math.max(0, Math.floor((end - Date.parse(source.started_at)) / 1000));
  return seconds < 60 ? `${seconds}s` : `${Math.floor(seconds / 60)}m ${seconds % 60}s`;
}

export function ExtractionBatchSourceProgress({ sources }: { sources: SourceProgress[] }) {
  const running = sources.filter((source) => source.status === "running").length;
  const pending = sources.filter((source) => source.status === "pending").length;
  return (
    <section className="flex flex-col gap-2">
      <div className="flex flex-wrap justify-between gap-2 text-xs text-muted-foreground">
        <span>Source activity</span>
        <span>
          {running} in progress · {pending} waiting
        </span>
      </div>
      <div className="max-h-64 divide-y divide-border overflow-y-auto rounded-md border border-border">
        {sources.map((source) => (
          <div
            key={source.source_id}
            className="flex flex-wrap items-center justify-between gap-3 px-3 py-2"
          >
            <div className="min-w-0">
              <p className="truncate text-sm font-medium">{source.employer_name}</p>
              <p className="truncate text-xs text-muted-foreground">
                {source.adapter_key} · {source.source_url}
              </p>
              {source.detail && source.status !== "succeeded" && (
                <p className="mt-1 text-xs text-destructive">{source.detail}</p>
              )}
            </div>
            <div className="shrink-0 text-right text-xs">
              <p
                className={
                  source.status === "running"
                    ? "font-semibold text-primary"
                    : "text-muted-foreground"
                }
              >
                {labels[source.status] ?? source.status.replaceAll("_", " ")}
              </p>
              <p className="text-muted-foreground">
                {elapsed(source)} · {source.jobs_received ?? 0} received
              </p>
              <p className="text-muted-foreground">
                {source.jobs_inserted ?? 0} inserted · {source.jobs_updated ?? 0} updated
              </p>
            </div>
          </div>
        ))}
        {!sources.length && (
          <p className="px-3 py-4 text-sm text-muted-foreground">
            No source progress has been recorded.
          </p>
        )}
      </div>
    </section>
  );
}
