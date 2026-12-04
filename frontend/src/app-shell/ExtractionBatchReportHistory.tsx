import { useEffect, useState } from "react";
import { FileText } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { scoutApi } from "../api";
import type { Employer, EmployerSource, ExtractionBatch } from "../api";
import { ExtractionBatchHistoryEntry } from "./ExtractionBatchHistoryEntry";

const active = ["queued", "running", "pause_requested", "paused", "cancel_requested"];
type Props = { refreshKey: string; employers: Employer[]; sources: EmployerSource[] };
export function ExtractionBatchReportHistory({ refreshKey, employers, sources }: Props) {
  const [batches, setBatches] = useState<ExtractionBatch[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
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
  const completed = batches.filter((batch) => !active.includes(batch.state));
  return (
    <section className="min-h-0 space-y-3 rounded-xl border bg-card p-4">
      <div className="flex items-center justify-between gap-2">
        <div>
          <h3 className="font-semibold">Extraction reports</h3>
          <p className="text-xs text-muted-foreground">
            Review each run and inspect source-level outcomes. Export CSV only when you need to
            share a run for debugging.
          </p>
        </div>
        <Badge variant="outline">{completed.length} reports</Badge>
      </div>
      {loading && (
        <p className="py-6 text-center text-sm text-muted-foreground">Loading reports…</p>
      )}
      {error && <p className="text-sm text-destructive">{error}</p>}
      {!loading &&
        !error &&
        completed.map((batch) => (
          <ExtractionBatchHistoryEntry
            key={batch.id}
            batch={batch}
            employers={employers}
            sources={sources}
          />
        ))}
      {!loading && !error && !completed.length && (
        <div className="py-10 text-center text-sm text-muted-foreground">
          <FileText className="mx-auto mb-2 h-6 w-6" />
          No extraction reports yet.
        </div>
      )}
    </section>
  );
}
