import { useState } from "react";
import { BarChart3, Play } from "lucide-react";
import { Button } from "@/components/ui/button";
import type { Employer, EmployerSource, ExtractionRun, ExtractionBatch } from "../api";
import { ExtractionBatchReportHistory } from "./ExtractionBatchReportHistory";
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
type View = "extraction" | "reports";
export function IngestionOperationsPanel(props: Props) {
  const [view, setView] = useState<View>("extraction");
  const [detail, setDetail] = useState<"sources" | "log">("sources");
  const [status, setStatus] = useState("all");
  const [search, setSearch] = useState("");
  const { employers, sources, batch } = props;
  return (
    <section className="flex min-h-0 flex-1 flex-col gap-3 overflow-hidden py-3">
      <nav className="flex shrink-0 justify-center" aria-label="Operations views">
        <div className="inline-flex items-center gap-1 border-b border-border">
          {(
            [
              { id: "extraction", label: "Extraction", icon: Play },
              { id: "reports", label: "Reports", icon: BarChart3 },
            ] as const
          ).map(({ id, label, icon: Icon }) => (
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
      {view === "reports" && (
        <div className="min-h-0 flex-1 overflow-y-auto">
          <ExtractionBatchReportHistory
            refreshKey={`${batch?.id ?? "none"}:${batch?.state ?? "none"}`}
            employers={employers}
            sources={sources}
          />
        </div>
      )}
    </section>
  );
}
