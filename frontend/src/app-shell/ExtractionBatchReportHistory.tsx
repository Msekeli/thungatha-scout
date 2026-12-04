import { useEffect, useMemo, useState } from "react";
import { FileText, Search } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { scoutApi } from "../api";
import type { Employer, EmployerSource } from "../api";
import { ExtractionBatchHistoryEntry } from "./ExtractionBatchHistoryEntry";

const activeStates = ["queued", "running", "pause_requested", "paused", "cancel_requested"];
const statusOptions = [
  "all",
  "queued",
  "running",
  "paused",
  "cancelled",
  "succeeded",
  "partial",
  "failed",
  "interrupted",
];
type Props = { refreshKey: string; employers: Employer[]; sources: EmployerSource[] };

export function ExtractionBatchReportHistory({ refreshKey, employers, sources }: Props) {
  const [batches, setBatches] = useState<ExtractionBatch[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [status, setStatus] = useState("all");
  const [search, setSearch] = useState("");

  useEffect(() => {
    let mounted = true;
    setLoading(true);
    scoutApi
      .listExtractionBatches()
      .then((items) => {
        if (mounted) {
          setBatches(items);
          setError("");
        }
      })
      .catch(() => {
        if (mounted) setError("Could not load extraction reports.");
      })
      .finally(() => {
        if (mounted) setLoading(false);
      });
    return () => {
      mounted = false;
    };
  }, [refreshKey]);

  const hasActive = batches.some((batch) => activeStates.includes(batch.state));
  useEffect(() => {
    if (!hasActive) return;
    const timer = window.setInterval(() => {
      scoutApi
        .listExtractionBatches()
        .then(setBatches)
        .catch(() => setError("Report refresh failed. Retry by reopening Reports."));
    }, 5000);
    return () => window.clearInterval(timer);
  }, [hasActive]);

  const visible = useMemo(
    () =>
      batches.filter((batch) => {
        const matchesStatus =
          status === "all" ||
          batch.state === status ||
          (status === "running" &&
            ["queued", "pause_requested", "cancel_requested"].includes(batch.state));
        const term = search.trim().toLowerCase();
        return matchesStatus && (!term || batch.id.toLowerCase().includes(term));
      }),
    [batches, search, status],
  );
  const activeCount = batches.filter((batch) => activeStates.includes(batch.state)).length;

  return (
    <section className="min-h-0 space-y-4 rounded-xl border bg-card p-4">
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="font-semibold">Extraction reports</h3>
          <p className="mt-1 text-xs text-muted-foreground">
            Inspect every run, including active and cancelled runs. Export CSV only when needed.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant="outline">{batches.length} runs</Badge>
          {activeCount > 0 && <Badge variant="secondary">{activeCount} active</Badge>}
        </div>
      </header>
      <div className="flex flex-wrap items-center gap-2">
        <div className="relative min-w-48 flex-1">
          <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
          <input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search by run ID…"
            aria-label="Search reports by run ID"
            className="h-9 w-full rounded-md border bg-background pl-9 pr-3 text-sm"
          />
        </div>
        <select
          value={status}
          onChange={(event) => setStatus(event.target.value)}
          aria-label="Filter reports by status"
          className="h-9 rounded-md border bg-background px-3 text-sm"
        >
          {statusOptions.map((item) => (
            <option key={item} value={item}>
              {item === "all" ? "All statuses" : item.replaceAll("_", " ")}
            </option>
          ))}
        </select>
      </div>
      {loading && (
        <p className="py-6 text-center text-sm text-muted-foreground">Loading reports…</p>
      )}
      {error && <p className="text-sm text-destructive">{error}</p>}
      {!loading &&
        !error &&
        visible.map((batch) => (
          <ExtractionBatchHistoryEntry
            key={batch.id}
            batch={batch}
            employers={employers}
            sources={sources}
          />
        ))}
      {!loading && !error && !visible.length && (
        <div className="py-10 text-center text-sm text-muted-foreground">
          <FileText className="mx-auto mb-2 h-6 w-6" />
          {batches.length ? "No reports match these filters." : "No extraction reports yet."}
        </div>
      )}
    </section>
  );
}
