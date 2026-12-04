import { Download } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import type { ExtractionBatch } from "../api";
import { ExtractionBatchSourceProgress } from "./ExtractionBatchSourceProgress";
import { downloadExtractionBatchCsv } from "./extraction-batch-csv";

export function ExtractionBatchHistoryEntry({ batch }: { batch: ExtractionBatch }) {
  return (
    <article className="space-y-3 border-t pt-3">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <p className="truncate text-sm font-medium">
              {batch.started_at ? new Date(batch.started_at).toLocaleString() : batch.id}
            </p>
            <Badge variant="outline">{batch.state}</Badge>
          </div>
          <p className="text-xs text-muted-foreground">
            {batch.successful_sources}/{batch.source_count} companies completed ·{" "}
            {batch.failed_sources} failed · {batch.vacancies_inserted} new vacancies ·{" "}
            {batch.vacancies_unchanged} duplicates
          </p>
        </div>
        <Button size="sm" variant="outline" onClick={() => downloadExtractionBatchCsv(batch)}>
          <Download className="mr-2 h-4 w-4" />
          Download CSV
        </Button>
      </div>
      <ExtractionBatchSourceProgress sources={batch.source_progress} />
    </article>
  );
}
