import { Badge } from "@/components/ui/badge";
import type { Employer, EmployerSource, ExtractionRun } from "../api";

type Props = {
  employer: Employer;
  sources: EmployerSource[];
  runs: Record<string, ExtractionRun[]>;
};
const dateLabel = (value?: string | null) =>
  value ? new Date(value).toLocaleString() : "Not recorded";
const failedOutcomes = ["transient_failure", "persistence_failure", "failed", "http_failure"];
const blockedOutcomes = ["blocked", "rate_limited"];
const goodRun = (run: ExtractionRun) => run.complete && ["success", "empty"].includes(run.outcome);

function Metric({ label, value }: { label: string; value: number | string }) {
  return (
    <div>
      <p className="text-xs text-muted-foreground">{label}</p>
      <p className="font-medium tabular-nums">{value}</p>
    </div>
  );
}

export function CompanyRetrievalRow({ employer, sources, runs }: Props) {
  const latest: ExtractionRun[] = [];
  let observedDelta = 0;
  let hasComparison = false;
  sources.forEach((source) => {
    const history = [...(runs[source.id] ?? [])].sort(
      (a, b) => new Date(b.started_at ?? 0).getTime() - new Date(a.started_at ?? 0).getTime(),
    );
    const current = history[0];
    if (!current) return;
    latest.push(current);
    const previous = history.slice(1).find(goodRun);
    if (goodRun(current) && previous) {
      observedDelta += current.jobs_received - previous.jobs_received;
      hasComparison = true;
    }
  });
  const received = latest.reduce((sum, run) => sum + run.jobs_received, 0);
  const added = latest.reduce((sum, run) => sum + run.jobs_inserted, 0);
  const updated = latest.reduce((sum, run) => sum + run.jobs_updated, 0);
  const unchanged = latest.reduce((sum, run) => sum + (run.jobs_unchanged ?? 0), 0);
  const failed = latest.some((run) => failedOutcomes.includes(run.outcome));
  const blocked = !failed && latest.some((run) => blockedOutcomes.includes(run.outcome));
  const partial = !failed && !blocked && latest.some((run) => !goodRun(run));
  const noChanges = latest.length > 0 && latest.every(goodRun) && added === 0 && updated === 0;
  const status = !latest.length
    ? "Never retrieved"
    : failed
      ? "Failed"
      : blocked
        ? "Blocked / limited"
        : partial
          ? "Partial"
          : noChanges
            ? "No changes"
            : "Retrieved";
  const statusClass = failed
    ? "border-destructive/30 bg-destructive/10 text-destructive"
    : blocked || partial || !latest.length
      ? "border-warning/30 bg-warning-surface text-warning"
      : noChanges
        ? "border-accent bg-accent text-accent-foreground"
        : "border-success/30 bg-success-surface text-success";
  const lastAttempt = latest
    .map((run) => run.started_at ?? "")
    .sort()
    .slice(-1)[0];
  return (
    <div className="grid gap-3 border-b border-[var(--scout-border)] px-4 py-4 transition-colors last:border-b-0 hover:bg-[var(--scout-surface-hover)] xl:grid-cols-[minmax(11rem,1.5fr)_repeat(5,minmax(4.5rem,.65fr))_auto] xl:items-center">
      <div className="min-w-0">
        <p className="truncate font-medium">{employer.name}</p>
        <p className="truncate text-xs text-muted-foreground">
          {sources.map((source) => source.adapter_key).join(", ") || "No registered source"}
        </p>
        <p className="text-xs text-muted-foreground">{dateLabel(lastAttempt)}</p>
      </div>
      <Metric label="Active vacancies" value={employer.vacancy_count ?? "Not loaded"} />
      <Metric label="New this run" value={added} />
      <Metric label="Updated" value={updated} />
      <Metric label="Unchanged" value={unchanged} />
      <Metric
        label="Observed vacancy Δ"
        value={hasComparison ? `${observedDelta > 0 ? "+" : ""}${observedDelta}` : "—"}
      />
      <Badge variant="outline" className={statusClass}>
        {status}
      </Badge>
    </div>
  );
}
