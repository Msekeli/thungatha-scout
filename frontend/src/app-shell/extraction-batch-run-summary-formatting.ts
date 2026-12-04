import type { ExtractionBatch } from "../api";

export const failedSourceStates = [
  "partial",
  "malformed",
  "transient_failure",
  "persistence_failure",
  "blocked",
  "rate_limited",
  "not_found",
  "failed",
  "interrupted",
];

export const extractionBatchStateLabels: Record<string, string> = {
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

export function formatBatchElapsed(batch: ExtractionBatch): string {
  if (!batch.started_at) return "Start time unavailable";
  const end = batch.finished_at ? Date.parse(batch.finished_at) : Date.now();
  const seconds = Math.max(0, Math.floor((end - Date.parse(batch.started_at)) / 1000));
  return seconds < 60 ? seconds + "s" : Math.floor(seconds / 60) + "m " + (seconds % 60) + "s";
}
