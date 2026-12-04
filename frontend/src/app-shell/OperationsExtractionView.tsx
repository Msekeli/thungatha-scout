import { Activity, HeartPulse, History, Layers, Play } from "lucide-react";
import { Button } from "@/components/ui/button";
import type { Employer, EmployerSource, ExtractionRun, ExtractionBatch } from "../api";
import { DashboardMetricCard } from "./DashboardMetricCard";
import { ExtractionBatchControls } from "./ExtractionBatchControls";
import { OperationsExtractionActivityPanel } from "./OperationsExtractionActivityPanel";

type Props = {
  employers: Employer[];
  sources: EmployerSource[];
  runs: Record<string, ExtractionRun[]>;
  running: boolean;
  onRunNow: () => void;
  batch: ExtractionBatch | null;
  batchLoading: boolean;
  batchActionPending: string | null;
  onPauseBatch: () => void;
  onResumeBatch: () => void;
  onCancelBatch: () => void;
  detail: "sources" | "log";
  onDetailChange: (value: "sources" | "log") => void;
  search: string;
  onSearchChange: (value: string) => void;
  status: string;
  onStatusChange: (value: string) => void;
};
const activeStates = ["queued", "running", "pause_requested", "paused", "cancel_requested"];
export function OperationsExtractionView(props: Props) {
  const {
    employers,
    sources,
    runs,
    running,
    onRunNow,
    batch,
    batchLoading,
    batchActionPending,
    onPauseBatch,
    onResumeBatch,
    onCancelBatch,
    detail,
    onDetailChange,
    search,
    onSearchChange,
    status,
    onStatusChange,
  } = props;
  const active = Boolean(batch && activeStates.includes(batch.state));
  const waitingLabel = active ? "Waiting" : "Not started";
  return (
    <div className="flex min-h-0 flex-1 flex-col gap-3 overflow-hidden">
      {batch && (
        <div className="grid shrink-0 grid-cols-2 gap-2 md:grid-cols-5">
          <DashboardMetricCard label="Total sources" value={batch.source_count} icon={Layers} />
          <DashboardMetricCard label="Completed" value={batch.completed_sources} icon={Activity} />
          <DashboardMetricCard
            label="Running"
            value={batch.source_progress.filter((x) => x.status === "running").length}
            icon={Play}
          />
          <DashboardMetricCard
            label={waitingLabel}
            value={batch.source_progress.filter((x) => x.status === "pending").length}
            icon={History}
          />
          <DashboardMetricCard label="Failed" value={batch.failed_sources} icon={HeartPulse} />
        </div>
      )}
      <div className="flex shrink-0 items-center justify-between gap-3">
        <p className="text-sm text-muted-foreground">
          {active
            ? "Live extraction activity across registered companies"
            : "Latest extraction results across registered companies"}
        </p>
        <Button
          onClick={onRunNow}
          disabled={
            running || batchLoading || active || batchActionPending === "start" || !sources.length
          }
        >
          <Play className="mr-2 h-4 w-4" />
          {batchActionPending === "start"
            ? "Starting extraction…"
            : active
              ? "Extraction running…"
              : batch
                ? "Start new extraction"
                : "Start extraction"}
        </Button>
      </div>
      <ExtractionBatchControls
        batch={batch}
        sourceCount={sources.length}
        loading={batchLoading}
        actionPending={batchActionPending}
        onPause={onPauseBatch}
        onResume={onResumeBatch}
        onCancel={onCancelBatch}
      />
      <OperationsExtractionActivityPanel
        batch={batch}
        employers={employers}
        sources={sources}
        runs={runs}
        loading={batchLoading}
        detail={detail}
        onDetailChange={onDetailChange}
        search={search}
        onSearchChange={onSearchChange}
        status={status}
        onStatusChange={onStatusChange}
      />
    </div>
  );
}
