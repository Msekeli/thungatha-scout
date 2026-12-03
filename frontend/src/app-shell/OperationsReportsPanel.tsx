import { BarChart3, Building2, CheckCircle2, AlertTriangle, BriefcaseBusiness } from "lucide-react";
import type { Employer, EmployerSource, ExtractionRun } from "../api";
import { DashboardMetricCard } from "./DashboardMetricCard";

type Props = {
  runs: Record<string, ExtractionRun[]>;
  employers: Employer[];
  sources: EmployerSource[];
};
export function OperationsReportsPanel({ runs, employers, sources }: Props) {
  const history = Object.values(runs).flat();
  const successful = history.filter(
    (run) => run.complete && ["success", "empty"].includes(run.outcome),
  );
  const failed = history.filter(
    (run) => !run.complete || !["success", "empty"].includes(run.outcome),
  );
  const received = history.reduce((sum, run) => sum + run.jobs_received, 0);
  const inserted = history.reduce((sum, run) => sum + run.jobs_inserted, 0);
  const updated = history.reduce((sum, run) => sum + run.jobs_updated, 0);
  return (
    <section className="min-h-0 flex-1 space-y-4 overflow-y-auto rounded-xl border bg-card p-4">
      <div>
        <h3 className="font-semibold">Extraction reports</h3>
        <p className="text-sm text-muted-foreground">
          Aggregated results from the extraction runs currently loaded.
        </p>
      </div>
      <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
        <DashboardMetricCard
          label="Registered companies"
          value={employers.length}
          icon={Building2}
        />
        <DashboardMetricCard label="Configured sources" value={sources.length} icon={BarChart3} />
        <DashboardMetricCard
          label="Successful runs"
          value={successful.length}
          icon={CheckCircle2}
        />
        <DashboardMetricCard
          label="Runs needing attention"
          value={failed.length}
          icon={AlertTriangle}
        />
      </div>
      <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
        {[
          ["Vacancies received", received],
          ["New vacancies", inserted],
          ["Updated vacancies", updated],
        ].map(([label, value]) => (
          <div key={label} className="rounded-lg border p-4">
            <p className="text-sm text-muted-foreground">{label}</p>
            <p className="mt-1 text-2xl font-semibold tabular-nums">
              {Number(value).toLocaleString()}
            </p>
          </div>
        ))}
      </div>
      <p className="text-xs text-muted-foreground">
        <BriefcaseBusiness className="mr-1 inline h-3.5 w-3.5" />
        These are historical totals from loaded source runs, not live batch counters. Downloadable
        batch CSV files are available in Run History.
      </p>
    </section>
  );
}
