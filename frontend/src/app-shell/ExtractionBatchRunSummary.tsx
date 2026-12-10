import { Activity } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import type { ExtractionBatch } from "../api";
import { ExtractionBatchProgressRing } from "./ExtractionBatchProgressRing";
import { extractionBatchProgressPercent } from "./extraction-batch-progress";
import {
  failedSourceStates,
  extractionBatchStateLabels,
  formatBatchElapsed,
} from "./extraction-batch-run-summary-formatting";

export function ExtractionBatchRunSummary({
  batch,
  sourceCount,
}: {
  batch: ExtractionBatch | null;
  sourceCount: number;
}) {
  const progress = batch?.source_progress ?? [];
  const count = (status: string) => progress.filter((source) => source.status === status).length;
  const succeeded = count("succeeded");
  const failed = progress.filter((source) => failedSourceStates.includes(source.status)).length;
  const waiting = count("pending");
  const running = count("running");
  const total = batch?.source_count ?? sourceCount;
  const finished = batch?.completed_sources ?? 0;
  const percentage = extractionBatchProgressPercent(finished, total);
  const active = Boolean(
    batch &&
      ["queued", "running", "pause_requested", "paused", "cancel_requested"].includes(batch.state),
  );
  const current = progress
    .filter((source) => source.status === "running")
    .map((source) => source.employer_name)
    .join(", ");
  return (
    <>
      <ExtractionBatchProgressRing value={percentage} />
      <div className="min-w-0 flex-1 space-y-2">
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="outline">
            {batch ? (extractionBatchStateLabels[batch.state] ?? batch.state) : "Ready"}
          </Badge>
          {active && running > 0 && <Activity className="h-4 w-4 animate-pulse text-primary" />}
          <p className="font-semibold">
            {!batch
              ? "Ready to extract"
              : current ||
                (batch.state === "paused"
                  ? "Extraction paused"
                  : active
                    ? "Waiting for next source"
                    : "Final extraction results")}
          </p>
        </div>
        <p className="text-xs text-muted-foreground">
          {batch?.started_at ? new Date(batch.started_at).toLocaleString() : "No run started"}
          {batch && (
            <>
              {" "}
              · {finished} of {total} sources finished · {formatBatchElapsed(batch)}
            </>
          )}
        </p>
        <div className="flex flex-wrap gap-x-5 gap-y-1 text-xs">
          <span>
            <strong>{total}</strong> total
          </span>
          <span>
            <strong>{succeeded}</strong> succeeded
          </span>
          <span>
            <strong>{failed}</strong> need attention
          </span>
          <span>
            <strong>{waiting}</strong> waiting
          </span>
          <span>
            <strong>{running}</strong> running
          </span>
        </div>
        {batch && (
          <p className="text-xs text-muted-foreground">
            {batch.vacancies_received} received · {batch.vacancies_inserted} inserted ·{" "}
            {batch.vacancies_unchanged} existing skipped · {batch.vacancies_excluded_freshness}{" "}
            freshness excluded
          </p>
        )}
        {batch?.current_stage && active && (
          <p className="text-xs text-muted-foreground">
            {batch.current_stage.replaceAll("_", " ")}
          </p>
        )}
        {batch?.detail && <p className="text-xs text-destructive">{batch.detail}</p>}
        {!batch && (
          <p className="text-xs text-muted-foreground">{sourceCount} configured sources ready</p>
        )}
      </div>
    </>
  );
}
