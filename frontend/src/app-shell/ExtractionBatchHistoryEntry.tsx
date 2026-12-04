import { useState } from "react";
import { ChevronDown, Download } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import type { Employer, EmployerSource, ExtractionBatch } from "../api";
import { ExtractionBatchSourceProgress } from "./ExtractionBatchSourceProgress";
import { downloadExtractionBatchCsv } from "./extraction-batch-csv";

type Props = { batch: ExtractionBatch; employers: Employer[]; sources: EmployerSource[] };
export function ExtractionBatchHistoryEntry({ batch, employers, sources }: Props) {
  const [expanded, setExpanded] = useState(false);
  return (
    <article className="space-y-3 border-t pt-3">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <button
          type="button"
          className="min-w-0 flex-1 text-left"
          onClick={() => setExpanded((value) => !value)}
          aria-expanded={expanded}
        >
          <span className="flex items-center gap-2">
            <span className="truncate text-sm font-medium">
              {batch.started_at ? new Date(batch.started_at).toLocaleString() : batch.id}
            </span>
            <Badge variant="outline">{batch.state}</Badge>
            <ChevronDown
              className={`h-4 w-4 transition-transform ${expanded ? "rotate-180" : ""}`}
            />
          </span>
          <span className="mt-1 block text-xs text-muted-foreground">
            {batch.successful_sources}/{batch.source_count} sources succeeded ·{" "}
            {batch.failed_sources} failed · {batch.vacancies_inserted} new vacancies ·{" "}
            {batch.vacancies_unchanged} unchanged
          </span>
        </button>
        <Button size="sm" variant="outline" onClick={() => downloadExtractionBatchCsv(batch)}>
          <Download className="mr-2 h-4 w-4" />
          Export CSV
        </Button>
      </div>
      {expanded && (
        <ExtractionBatchSourceProgress
          sources={batch.source_progress}
          employers={employers}
          employerSources={sources}
        />
      )}
    </article>
  );
}
