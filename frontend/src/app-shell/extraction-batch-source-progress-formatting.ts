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

export const sourceProgressLabel = (status: string) =>
  ({ pending: "Waiting", running: "Running", succeeded: "Completed", partial: "Partial", cancelled: "Cancelled", interrupted: "Interrupted" }[status] ?? status.replaceAll("_", " "));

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
  return (
    source.employer_name.toLowerCase().includes(search.toLowerCase()) &&
    (status === "all" ||
      (status === "failed" ? isFailedSourceProgress(source.status) : status === "stopped" ? ["cancelled", "interrupted"].includes(source.status) : source.status === status))
  );
}
