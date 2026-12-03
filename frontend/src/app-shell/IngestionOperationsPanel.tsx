import { useState } from "react";
import { BarChart3, HeartPulse, History, Play } from "lucide-react";
import { Button } from "@/components/ui/button";
import type { Employer, EmployerSource, ExtractionRun, ExtractionBatch } from "../api";
import { SourceStatusPanel } from "./SourceStatusPanel";
import { ExtractionBatchReportHistory } from "./ExtractionBatchReportHistory";
import { OperationsReportsPanel } from "./OperationsReportsPanel";
import { OperationsExtractionView } from "./OperationsExtractionView";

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
const views: { id: View; label: string; icon: typeof Play }[] = [
  { id: "extraction", label: "Extraction", icon: Play },
  { id: "history", label: "Run History", icon: History },
  { id: "reports", label: "Reports", icon: BarChart3 },
  { id: "health", label: "Source Health", icon: HeartPulse },
];
export function IngestionOperationsPanel(props: Props) {
  const [view, setView] = useState<View>("extraction");
  const [detail, setDetail] = useState<"sources" | "log" | "summary">("sources");
  const [status, setStatus] = useState("all");
  const [search, setSearch] = useState("");
  const { employers, sources, runs, batch } = props;
  return (
    <section className="flex min-h-0 flex-1 flex-col gap-3 overflow-hidden py-3">
      <nav className="flex shrink-0 justify-center" aria-label="Operations views">
        <div className="inline-flex flex-wrap items-center gap-1 border-b border-border">
          {views.map(({ id, label, icon: Icon }) => (
            <Button
              key={id}
              size="sm"
              variant="ghost"
              className={`rounded-none border-b-2 px-4 ${view === id ? "border-primary text-foreground font-semibold" : "border-transparent text-muted-foreground hover:text-foreground"}`}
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
        <OperationsExtractionView
          {...props}
          detail={detail}
          onDetailChange={setDetail}
          search={search}
          onSearchChange={setSearch}
          status={status}
          onStatusChange={setStatus}
        />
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
