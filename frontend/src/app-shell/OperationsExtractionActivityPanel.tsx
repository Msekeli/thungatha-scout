import { Button } from "@/components/ui/button";
import type { Employer, EmployerSource, ExtractionRun, ExtractionBatch } from "../api";
import { ExtractionBatchSourceProgress } from "./ExtractionBatchSourceProgress";
import { RecentRetrievalsPanel } from "./RecentRetrievalsPanel";
import { OperationsReportsPanel } from "./OperationsReportsPanel";

type Props = {
  active: ExtractionBatch | null;
  employers: Employer[];
  sources: EmployerSource[];
  runs: Record<string, ExtractionRun[]>;
  loading: boolean;
  detail: "sources" | "log" | "summary";
  onDetailChange: (value: "sources" | "log" | "summary") => void;
  search: string;
  onSearchChange: (value: string) => void;
  status: string;
  onStatusChange: (value: string) => void;
};
export function OperationsExtractionActivityPanel(props: Props) {
  const {
    active,
    employers,
    sources,
    runs,
    loading,
    detail,
    onDetailChange,
    search,
    onSearchChange,
    status,
    onStatusChange,
  } = props;
  return (
    <div className="flex min-h-0 flex-1 flex-col overflow-hidden rounded-xl border bg-card">
      <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b px-3 py-2">
        <div className="flex gap-1">
          {(["sources", "log", "summary"] as const).map((item) => (
            <Button
              key={item}
              size="sm"
              variant={detail === item ? "secondary" : "ghost"}
              onClick={() => onDetailChange(item)}
            >
              {item === "sources" ? "Live Sources" : item === "log" ? "Run Log" : "Summary"}
            </Button>
          ))}
        </div>
        {detail === "sources" && active && (
          <div className="flex gap-2">
            <input
              value={search}
              onChange={(e) => onSearchChange(e.target.value)}
              placeholder="Search company…"
              className="h-8 w-44 rounded-md border bg-background px-2 text-xs"
            />
            <select
              value={status}
              onChange={(e) => onStatusChange(e.target.value)}
              className="h-8 rounded-md border bg-background px-2 text-xs"
            >
              <option value="all">All statuses</option>
              <option value="running">Running</option>
              <option value="pending">Waiting</option>
              <option value="succeeded">Completed</option>
              <option value="failed">Failed / attention</option>
            </select>
          </div>
        )}
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto">
        {detail === "sources" && active && (
          <ExtractionBatchSourceProgress
            sources={active.source_progress}
            search={search}
            status={status}
          />
        )}
        {detail === "sources" && !active && (
          <div className="flex h-full min-h-40 flex-col items-center justify-center px-6 text-center">
            <p className="font-medium">
              {loading ? "Restoring extraction status…" : "No active extraction"}
            </p>
            <p className="mt-1 text-sm text-muted-foreground">
              {loading
                ? "Checking whether a run is already in progress."
                : "Company activity will appear here when you start a run. Previous runs are available in Run History."}
            </p>
          </div>
        )}
        {detail === "log" && (
          <RecentRetrievalsPanel employers={employers} sources={sources} runs={runs} />
        )}
        {detail === "summary" && (
          <OperationsReportsPanel runs={runs} employers={employers} sources={sources} />
        )}
      </div>
    </div>
  );
}
