import { Activity } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import type { ExtractionBatchSourceProgress } from "../api";
import { CompanyLogo } from "./CompanyLogo";
import { ExtractionBatchSourceDiagnostics } from "./extraction-batch-source-diagnostics";
import {
  isFailedSourceProgress,
  sourceProgressElapsed,
  sourceProgressLabel,
} from "./extraction-batch-source-progress-formatting";

export function ExtractionBatchSourceProgressRow({
  source,
  logoUrl,
}: {
  source: ExtractionBatchSourceProgress;
  logoUrl?: string | null;
}) {
  const running = source.status === "running";
  const failed = isFailedSourceProgress(source.status);
  return (
    <div
      className={`grid grid-cols-[minmax(12rem,1.5fr)_7rem_7rem_8rem_6rem] items-center gap-3 border-b px-4 py-2.5 text-xs ${running ? "bg-primary/5" : ""}`}
    >
      <div className="flex min-w-0 items-center gap-2.5">
        <CompanyLogo name={source.employer_name} logoUrl={logoUrl} />
        <div className="min-w-0">
          <p className="flex items-center gap-2 truncate font-medium">
            {running && <Activity className="h-3.5 w-3.5 shrink-0 animate-pulse text-primary" />}
            {source.employer_name}
          </p>
          <p className="truncate text-muted-foreground">
            {source.adapter_key} · {source.source_url}
          </p>
          {source.detail && (
            <p title={source.detail} className="truncate text-destructive">
              {source.detail}
            </p>
          )}
          <ExtractionBatchSourceDiagnostics source={source} />
        </div>
      </div>
      <Badge variant={failed ? "destructive" : running ? "default" : "secondary"}>
        {sourceProgressLabel(source.status)}
      </Badge>
      <span>
        {running
          ? "In progress"
          : source.status === "succeeded"
            ? "Done"
            : source.status === "empty"
              ? "No vacancies"
              : "—"}
      </span>
      <span className="tabular-nums">
        {source.jobs_received ?? "—"} received · {source.jobs_inserted ?? 0} new
      </span>
      <span className="tabular-nums text-muted-foreground">{sourceProgressElapsed(source)}</span>
    </div>
  );
}
