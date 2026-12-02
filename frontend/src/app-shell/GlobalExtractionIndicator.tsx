import type { ExtractionBatch } from "../api";

export function GlobalExtractionIndicator({ batch }: { batch: ExtractionBatch | null }) {
  if (
    !batch ||
    !["queued", "running", "pause_requested", "paused", "cancel_requested"].includes(batch.state)
  ) {
    return null;
  }
  const running =
    batch.source_progress?.filter((source) => source.status === "running").length ?? 0;
  const label =
    batch.state === "paused"
      ? "Extraction paused"
      : batch.state === "cancel_requested"
        ? "Cancelling extraction"
        : batch.state === "pause_requested"
          ? "Pausing extraction"
          : "Extraction running";
  return (
    <div
      className="my-2 flex items-center gap-2 rounded-md border border-border bg-card px-3 py-2 text-xs text-muted-foreground"
      role="status"
    >
      <span className="h-2 w-2 rounded-full bg-primary" />
      <span>{label}</span>
      <span>
        · {batch.completed_sources}/{batch.source_count} complete · {running} active
      </span>
      <span className="ml-auto">Operations has the run controls</span>
    </div>
  );
}
