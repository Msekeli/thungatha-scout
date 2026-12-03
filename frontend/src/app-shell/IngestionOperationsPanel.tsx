import { useState } from "react";
import { Activity, BarChart3, HeartPulse, History, Layers, Play } from "lucide-react";
import { Button } from "@/components/ui/button";
import type { Employer, EmployerSource, ExtractionRun, ExtractionBatch } from "../api";
import { DashboardMetricCard } from "./DashboardMetricCard";
import { SourceStatusPanel } from "./SourceStatusPanel";
import { ExtractionBatchControls } from "./ExtractionBatchControls";
import { ExtractionBatchReportHistory } from "./ExtractionBatchReportHistory";
import { ExtractionBatchSourceProgress } from "./ExtractionBatchSourceProgress";
import { RecentRetrievalsPanel } from "./RecentRetrievalsPanel";
import { OperationsReportsPanel } from "./OperationsReportsPanel";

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
};
type View = "extraction" | "history" | "reports" | "health";
type Detail = "sources" | "log" | "summary";
const views: { id: View; label: string; icon: typeof Play }[] = [
  { id: "extraction", label: "Extraction", icon: Play },
  { id: "history", label: "Run History", icon: History },
  { id: "reports", label: "Reports", icon: BarChart3 },
  { id: "health", label: "Source Health", icon: HeartPulse },
];
export function IngestionOperationsPanel(props: Props) {
  const [view, setView] = useState<View>("extraction");
  const [detail, setDetail] = useState<Detail>("sources");
  const [status, setStatus] = useState("all");
  const [search, setSearch] = useState("");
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
  } = props;
  const activeBatch = batch && ["queued", "running", "pause_requested", "paused", "cancel_requested"].includes(batch.state) ? batch : null;
  const completed = activeBatch?.completed_sources ?? 0;
  return (
    <section className="flex min-h-0 flex-1 flex-col gap-3 overflow-hidden py-3">
      <nav className="flex shrink-0 justify-center" aria-label="Operations views">
        <div className="inline-flex flex-wrap rounded-xl border bg-card p-1">
          {views.map(({ id, label, icon: Icon }) => (
            <Button
              key={id}
              size="sm"
              variant={view === id ? "default" : "ghost"}
              onClick={() => setView(id)}
              aria-pressed={view === id}
            >
              <Icon className="mr-2 h-4 w-4" />
              {label}
            </Button>
          ))}
        </div>
      </nav>
      {view === "extraction" && (
        <div className="flex min-h-0 flex-1 flex-col gap-3 overflow-hidden">
          {activeBatch && <div className="grid shrink-0 grid-cols-2 gap-2 md:grid-cols-5">
            <DashboardMetricCard label="Total sources" value={sources.length} icon={Layers} />
            <DashboardMetricCard label="Completed" value={completed} icon={Activity} />
            <DashboardMetricCard
              label="Running"
              value={activeBatch?.source_progress.filter((x) => x.status === "running").length ?? 0}
              icon={Play}
            />
            <DashboardMetricCard
              label="Waiting"
              value={activeBatch ? activeBatch.source_progress.filter((x) => x.status === "pending").length : 0}
              icon={History}
            />
            <DashboardMetricCard
              label="Failed"
              value={activeBatch?.failed_sources ?? 0}
              icon={HeartPulse}
            />
          </div>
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
            batch={activeBatch}
            sourceCount={sources.length}
            loading={batchLoading}
            actionPending={batchActionPending}
            onPause={onPauseBatch}
            onResume={onResumeBatch}
            onCancel={onCancelBatch}
          />
          <div className="flex min-h-0 flex-1 flex-col overflow-hidden rounded-xl border bg-card">
            <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b px-3 py-2">
              <div className="flex gap-1">
                {(["sources", "log", "summary"] as Detail[]).map((item) => (
                  <Button
                    key={item}
                    size="sm"
                    variant={detail === item ? "secondary" : "ghost"}
                    onClick={() => setDetail(item)}
                  >
                    {item === "sources" ? "Live Sources" : item === "log" ? "Run Log" : "Summary"}
                  </Button>
                ))}
              </div>
              {detail === "sources" && (
                <div className="flex gap-2">
                  <input
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                    placeholder="Search company…"
                    className="h-8 w-44 rounded-md border bg-background px-2 text-xs"
                  />
                  <select
                    value={status}
                    onChange={(e) => setStatus(e.target.value)}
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
              {detail === "sources" && (
                <ExtractionBatchSourceProgress
                  sources={activeBatch?.source_progress ?? []}
                  search={search}
                  status={status}
                />
              )}
              {detail === "sources" && !activeBatch && <div className="flex h-full min-h-40 flex-col items-center justify-center px-6 text-center"><p className="font-medium">{batchLoading ? "Restoring extraction status…" : "No active extraction"}</p><p className="mt-1 text-sm text-muted-foreground">{batchLoading ? "Checking whether a run is already in progress." : "Company activity will appear here when you start a run. Previous runs are available in Run History."}</p></div>}
              {detail === "log" && (
                <RecentRetrievalsPanel employers={employers} sources={sources} runs={runs} />
              )}
              {detail === "summary" && (
                <OperationsReportsPanel runs={runs} employers={employers} sources={sources} />
              )}
            </div>
          </div>
        </div>
      )}
      {view === "history" && (
        <div className="min-h-0 flex-1 overflow-y-auto">
          <ExtractionBatchReportHistory
            refreshKey={`${batch?.id ?? "none"}:${batch?.state ?? "none"}`}
          />
        </div>
      )}
      {view === "reports" && (
        <OperationsReportsPanel runs={runs} employers={employers} sources={sources} />
      )}
      {view === "health" && (
        <div className="min-h-0 flex-1 overflow-y-auto">
          <SourceStatusPanel employers={employers} sources={sources} runs={runs} />
        </div>
      )}
    </section>
  );
}
