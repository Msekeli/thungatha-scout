import type { ExtractionBatchSourceProgress } from "../api";

const failedStates = [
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

export const isFailedSourceProgress = (status: string) => failedStates.includes(status);

const sourceLabels: Record<string, string> = {
  pending: "Waiting",
  running: "Running",
  succeeded: "Completed",
  empty: "Empty result",
  partial: "Partial",
  cancelled: "Cancelled",
  interrupted: "Interrupted",
  transient_failure: "Transient failure",
  persistence_failure: "Persistence failure",
  rate_limited: "Rate limited",
  not_found: "Source not found",
  malformed: "Malformed data",
  blocked: "Blocked",
  failed: "Failed",
};
export const sourceProgressLabel = (status: string) =>
  sourceLabels[status] ?? status.replaceAll("_", " ");

export function sourceProgressElapsed(source: ExtractionBatchSourceProgress): string {
  if (!source.started_at) return "—";
  const end = source.finished_at ? Date.parse(source.finished_at) : Date.now();
  const seconds = Math.max(0, Math.floor((end - Date.parse(source.started_at)) / 1000));
  return seconds < 60 ? seconds + "s" : Math.floor(seconds / 60) + "m";
}

export function matchesSourceProgressFilters(
  source: ExtractionBatchSourceProgress,
  search: string,
  status: string,
): boolean {
  const matchesStatus =
    status === "all" ||
    (status === "failed" && isFailedSourceProgress(source.status)) ||
    (status === "stopped" && ["cancelled", "interrupted"].includes(source.status)) ||
    source.status === status;
  return source.employer_name.toLowerCase().includes(search.toLowerCase()) && matchesStatus;
}
