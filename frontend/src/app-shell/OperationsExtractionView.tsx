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
  detail: "sources" | "log" | "summary";
  onDetailChange: (value: "sources" | "log" | "summary") => void;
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
  const active = batch && activeStates.includes(batch.state) ? batch : null;
  return (
    <div className="flex min-h-0 flex-1 flex-col gap-3 overflow-hidden">
      {active && (
        <div className="grid shrink-0 grid-cols-2 gap-2 md:grid-cols-5">
          <DashboardMetricCard label="Total sources" value={sources.length} icon={Layers} />
          <DashboardMetricCard label="Completed" value={active.completed_sources} icon={Activity} />
          <DashboardMetricCard
            label="Running"
            value={active.source_progress.filter((x) => x.status === "running").length}
            icon={Play}
          />
          <DashboardMetricCard
            label="Waiting"
            value={active.source_progress.filter((x) => x.status === "pending").length}
            icon={History}
          />
          <DashboardMetricCard label="Failed" value={active.failed_sources} icon={HeartPulse} />
        </div>
      )}
      <div className="flex shrink-0 items-center justify-between gap-3">
        <p className="text-sm text-muted-foreground">
          Live extraction activity across registered companies
        </p>
        <Button onClick={onRunNow} disabled={running || batchLoading || !sources.length}>
          <Play className="mr-2 h-4 w-4" />
          {running ? "Extraction running…" : "Start extraction"}
        </Button>
      </div>
      <ExtractionBatchControls
        batch={active}
        sourceCount={sources.length}
        loading={batchLoading}
        actionPending={batchActionPending}
        onPause={onPauseBatch}
        onResume={onResumeBatch}
        onCancel={onCancelBatch}
      />
      <OperationsExtractionActivityPanel
        active={active}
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
