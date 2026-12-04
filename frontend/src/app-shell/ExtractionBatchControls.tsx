import { CircleDashed, Play } from "lucide-react";
import { Button } from "@/components/ui/button";
import type { ExtractionBatch } from "../api";
import { ExtractionBatchActionButtons } from "./ExtractionBatchActionButtons";
import { ExtractionBatchRunSummary } from "./ExtractionBatchRunSummary";

type Props = {
  batch: ExtractionBatch | null;
  sourceCount: number;
  loading: boolean;
  running: boolean;
  actionPending: string | null;
  onStart: () => void;
  onPause: () => void;
  onResume: () => void;
  onCancel: () => void;
};
const activeStates = ["queued", "running", "pause_requested", "paused", "cancel_requested"];
export function ExtractionBatchControls(props: Props) {
  const {
    batch,
    sourceCount,
    loading,
    running,
    actionPending,
    onStart,
    onPause,
    onResume,
    onCancel,
  } = props;
  const active = Boolean(batch && activeStates.includes(batch.state));
  return (
    <section className="flex shrink-0 flex-wrap items-center gap-5 rounded-xl border bg-card p-4">
      <ExtractionBatchRunSummary batch={batch} sourceCount={sourceCount} />
      <div className="flex shrink-0 items-center gap-2">
        {!active ? (
          <Button
            onClick={onStart}
            disabled={running || loading || actionPending === "start" || !sourceCount}
          >
            <Play className="mr-2 h-4 w-4" />
            {actionPending === "start"
              ? "Starting…"
              : batch
                ? "Start new extraction"
                : "Start extraction"}
          </Button>
        ) : (
          <ExtractionBatchActionButtons
            state={batch!.state}
            pending={actionPending}
            onPause={onPause}
            onResume={onResume}
            onCancel={onCancel}
          />
        )}
        {!batch && loading && (
          <CircleDashed className="h-4 w-4 animate-spin text-muted-foreground" />
        )}
      </div>
    </section>
  );
}
