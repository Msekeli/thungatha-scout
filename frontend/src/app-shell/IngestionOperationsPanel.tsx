import { Activity, AlertTriangle, Building2, CheckCircle2, Play } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import type { Employer, EmployerSource, ExtractionRun, ExtractionBatch } from "../api";
import { DashboardMetricCard } from "./DashboardMetricCard";
import { SourceStatusPanel } from "./SourceStatusPanel";
import { ExtractionBatchControls } from "./ExtractionBatchControls";
import { ExtractionBatchReportHistory } from "./ExtractionBatchReportHistory";

type Props = {
  employers: Employer[];
  sources: EmployerSource[];
  runs: Record<string, ExtractionRun[]>;
  running: boolean;
  onRunNow: () => void;
  batch: ExtractionBatch | null;
  batchActionPending: string | null;
  onPauseBatch: () => void;
  onResumeBatch: () => void;
  onCancelBatch: () => void;
};
const successful = (run: ExtractionRun) =>
  run.complete && ["success", "empty"].includes(run.outcome);
const attention = (run: ExtractionRun) => !successful(run);

export function IngestionOperationsPanel(props: Props) {
  const {
    employers,
    sources,
    runs,
    running,
    onRunNow,
    batch,
    batchActionPending,
    onPauseBatch,
    onResumeBatch,
    onCancelBatch,
  } = props;
  const history = Object.values(runs).flat();
  const successfulRuns = history.filter(successful).length;
  const attentionRuns = history.filter(attention).length;
  return (
    <section className="flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto py-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-semibold tracking-tight">Extraction operations</h2>
          <p className="text-sm text-muted-foreground">
            Monitor live runs and investigate company source health.
          </p>
        </div>
        <Button onClick={onRunNow} disabled={running || !sources.length}>
          <Play className="mr-2 h-4 w-4" />
          {running ? "Extraction running…" : "Start extraction"}
        </Button>
      </div>
      {batch ? (
        <ExtractionBatchControls
          batch={batch}
          actionPending={batchActionPending}
          onPause={onPauseBatch}
          onResume={onResumeBatch}
          onCancel={onCancelBatch}
        />
      ) : (
        <div className="rounded-xl border bg-card p-6 text-center">
          <p className="font-medium">No extraction run yet</p>
          <p className="mt-1 text-sm text-muted-foreground">
            Start an extraction to monitor each registered source here.
          </p>
        </div>
      )}
      <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
        <DashboardMetricCard
          label="Registered companies"
          value={employers.length}
          icon={Building2}
        />
        <DashboardMetricCard label="Configured sources" value={sources.length} icon={Activity} />
        <DashboardMetricCard
          label="Successful historical runs"
          value={successfulRuns}
          icon={CheckCircle2}
        />
        <DashboardMetricCard
          label="Historical runs needing review"
          value={attentionRuns}
          icon={AlertTriangle}
        />
      </div>
      <div className="flex items-center gap-2 text-xs text-muted-foreground">
        <Badge variant="outline">History</Badge> Historical totals are separate from the live run
        above and use the loaded run history.
      </div>
      <ExtractionBatchReportHistory
        refreshKey={`${batch?.id ?? "none"}:${batch?.state ?? "none"}`}
      />
      <SourceStatusPanel employers={employers} sources={sources} runs={runs} />
    </section>
  );
}
