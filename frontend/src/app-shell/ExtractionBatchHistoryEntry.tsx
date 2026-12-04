import { useState } from "react";
import { ChevronDown, Download, Eye, EyeOff } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import type { Employer, EmployerSource, ExtractionBatch } from "../api";
import { ExtractionBatchSourceProgress } from "./ExtractionBatchSourceProgress";
import { downloadExtractionBatchCsv } from "./extraction-batch-csv";
import {
  activeExtractionReportStates,
  extractionReportLabels,
  extractionReportStatusStyles,
} from "./extraction-batch-report-status";

type Props = { batch: ExtractionBatch; employers: Employer[]; sources: EmployerSource[] };
export function ExtractionBatchHistoryEntry({ batch, employers, sources }: Props) {
  const [expanded, setExpanded] = useState(false);
  const active = activeExtractionReportStates.includes(batch.state);
  const reportDate = batch.started_at ?? batch.created_at;
  const title = reportDate ? new Date(reportDate).toLocaleString() : "Start time unavailable";
  return (
    <article className="space-y-3 rounded-lg border bg-background/40 p-3">
      <div className="flex flex-wrap items-center gap-3">
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="outline" className={extractionReportStatusStyles[batch.state] ?? ""}>
              {extractionReportLabels[batch.state] ?? batch.state}
            </Badge>
            {active && <span className="text-xs text-sky-400">Live</span>}
            <span className="text-sm font-medium">{title}</span>
          </div>
          <p className="mt-1 truncate font-mono text-[11px] text-muted-foreground" title={batch.id}>
            Run ID: {batch.id}
          </p>
          <p className="mt-1 text-xs text-muted-foreground">
            {batch.completed_sources}/{batch.source_count} sources completed ·{" "}
            {batch.successful_sources} succeeded · {batch.failed_sources} failed ·{" "}
            {batch.vacancies_inserted} new vacancies
          </p>
          {batch.detail && <p className="mt-1 text-xs text-destructive">{batch.detail}</p>}
        </div>
        <div className="flex shrink-0 items-center gap-2">
          <Button size="sm" variant="outline" onClick={() => setExpanded((value) => !value)}>
            {expanded ? <EyeOff className="mr-2 h-4 w-4" /> : <Eye className="mr-2 h-4 w-4" />}
            {expanded ? "Hide report" : "View report"}
            <ChevronDown
              className={`ml-2 h-4 w-4 transition-transform ${expanded ? "rotate-180" : ""}`}
            />
          </Button>
          <Button size="sm" variant="outline" onClick={() => downloadExtractionBatchCsv(batch)}>
            <Download className="mr-2 h-4 w-4" /> Export CSV
          </Button>
        </div>
      </div>
      {expanded && (
        <div className="border-t pt-3">
          <div className="mb-3 grid gap-2 text-xs sm:grid-cols-3">
            <p>
              <span className="text-muted-foreground">Started:</span>{" "}
              {batch.started_at ? new Date(batch.started_at).toLocaleString() : "—"}
            </p>
            <p>
              <span className="text-muted-foreground">Finished:</span>{" "}
              {batch.finished_at
                ? new Date(batch.finished_at).toLocaleString()
                : active
                  ? "Still running"
                  : "—"}
            </p>
            <p>
              <span className="text-muted-foreground">Sources:</span> {batch.source_count}
            </p>
          </div>
          <ExtractionBatchSourceProgress
            sources={batch.source_progress}
            employers={employers}
            employerSources={sources}
          />
        </div>
      )}
    </article>
  );
}
