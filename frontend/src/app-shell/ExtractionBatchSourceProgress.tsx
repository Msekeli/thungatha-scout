import { Activity } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import type {
  Employer,
  EmployerSource,
  ExtractionBatchSourceProgress as SourceProgress,
} from "../api";
import { CompanyLogo } from "./CompanyLogo";

const failed = [
  "transient_failure",
  "persistence_failure",
  "blocked",
  "rate_limited",
  "not_found",
  "failed",
  "interrupted",
];
const label = (status: string) =>
  status === "pending"
    ? "Waiting"
    : status === "running"
      ? "Running"
      : status === "succeeded"
        ? "Completed"
        : status.replaceAll("_", " ");
function elapsed(source: SourceProgress) {
  if (!source.started_at) return "—";
  const end = source.finished_at ? Date.parse(source.finished_at) : Date.now();
  const seconds = Math.max(0, Math.floor((end - Date.parse(source.started_at)) / 1000));
  return seconds < 60 ? seconds + "s" : Math.floor(seconds / 60) + "m";
}
type Props = {
  sources: SourceProgress[];
  employers: Employer[];
  employerSources: EmployerSource[];
  search?: string;
  status?: string;
};
export function ExtractionBatchSourceProgress({
  sources,
  employers,
  employerSources,
  search = "",
  status = "all",
}: Props) {
  const visible = sources.filter(
    (source) =>
      source.employer_name.toLowerCase().includes(search.toLowerCase()) &&
      (status === "all" ||
        (status === "failed" ? failed.includes(source.status) : source.status === status)),
  );
  const logoBySource = new Map(
    employerSources.map((source) => [
      source.id,
      employers.find((employer) => employer.id === source.employer_id)?.logo_url,
    ]),
  );
  return (
    <div className="min-w-[680px]">
      <div className="grid grid-cols-[minmax(12rem,1.5fr)_7rem_7rem_8rem_6rem] gap-3 border-b bg-muted/40 px-4 py-2 text-xs font-semibold text-muted-foreground">
        <span>Company / source</span>
        <span>Status</span>
        <span>Progress</span>
        <span>Vacancies</span>
        <span>Elapsed</span>
      </div>
      {visible.map((source) => {
        const isRunning = source.status === "running";
        const isFailed = failed.includes(source.status);
        return (
          <div
            key={source.source_id}
            className={`grid grid-cols-[minmax(12rem,1.5fr)_7rem_7rem_8rem_6rem] items-center gap-3 border-b px-4 py-2.5 text-xs ${isRunning ? "bg-primary/5" : ""}`}
          >
            <div className="flex min-w-0 items-center gap-2.5">
              <CompanyLogo
                name={source.employer_name}
                logoUrl={logoBySource.get(source.source_id)}
              />
              <div className="min-w-0">
                <p className="flex items-center gap-2 truncate font-medium">
                  {isRunning && (
                    <Activity className="h-3.5 w-3.5 shrink-0 animate-pulse text-primary" />
                  )}
                  {source.employer_name}
                </p>
                <p className="truncate text-muted-foreground">
                  {source.adapter_key} · {source.source_url}
                </p>
                {source.detail && <p className="truncate text-destructive">{source.detail}</p>}
              </div>
            </div>
            <Badge variant={isFailed ? "destructive" : isRunning ? "default" : "secondary"}>
              {label(source.status)}
            </Badge>
            <span>{isRunning ? "In progress" : source.status === "succeeded" ? "Done" : "—"}</span>
            <span className="tabular-nums">
              {source.jobs_received ?? "—"} received · {source.jobs_inserted ?? 0} new
            </span>
            <span className="tabular-nums text-muted-foreground">{elapsed(source)}</span>
          </div>
        );
      })}
      {!visible.length && (
        <p className="px-4 py-8 text-center text-sm text-muted-foreground">
          No sources match these filters.
        </p>
      )}
      {!sources.length && (
        <p className="px-4 py-8 text-center text-sm text-muted-foreground">
          Start an extraction to see company activity.
        </p>
      )}
    </div>
  );
}
