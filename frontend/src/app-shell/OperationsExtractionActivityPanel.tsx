import type { Employer, EmployerSource, ExtractionBatch } from "../api";
import { ExtractionBatchSourceProgress } from "./ExtractionBatchSourceProgress";

type Props = {
  batch: ExtractionBatch | null;
  employers: Employer[];
  sources: EmployerSource[];
  loading: boolean;
  search: string;
  onSearchChange: (value: string) => void;
  status: string;
  onStatusChange: (value: string) => void;
};
export function OperationsExtractionActivityPanel({
  batch,
  employers,
  sources,
  loading,
  search,
  onSearchChange,
  status,
  onStatusChange,
}: Props) {
  return (
    <div className="flex min-h-0 flex-1 flex-col overflow-hidden rounded-xl border bg-card">
      <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b px-3 py-2">
        <h3 className="text-sm font-semibold">Company extraction activity</h3>
        {batch && (
          <div className="flex gap-2">
            <input
              value={search}
              onChange={(event) => onSearchChange(event.target.value)}
              placeholder="Search company…"
              aria-label="Search companies"
              className="h-8 w-44 rounded-md border bg-background px-2 text-xs"
            />
            <select
              value={status}
              onChange={(event) => onStatusChange(event.target.value)}
              aria-label="Filter source status"
              className="h-8 rounded-md border bg-background px-2 text-xs"
            >
              <option value="all">All statuses</option>
              <option value="running">Running</option>
              <option value="pending">Waiting</option>
              <option value="succeeded">Completed</option>
              <option value="empty">Empty result</option>
              <option value="failed">Failed / attention</option>
              <option value="stopped">Cancelled / interrupted</option>
            </select>
          </div>
        )}
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto">
        {batch ? (
          <ExtractionBatchSourceProgress
            sources={batch.source_progress}
            employers={employers}
            employerSources={sources}
            search={search}
            status={status}
          />
        ) : (
          <div className="flex h-full min-h-40 flex-col items-center justify-center px-6 text-center">
            <p className="font-medium">
              {loading ? "Restoring extraction status…" : "No extraction run yet"}
            </p>
            <p className="mt-1 text-sm text-muted-foreground">
              {loading
                ? "Checking whether a run is already in progress."
                : "Start an extraction to see live company activity here."}
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
