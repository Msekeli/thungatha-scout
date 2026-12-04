import { LoaderCircle, Pause, Play, Square } from "lucide-react";
import { Button } from "@/components/ui/button";

type Props = {
  state: string;
  pending: string | null;
  onPause: () => void;
  onResume: () => void;
  onCancel: () => void;
};
export function ExtractionBatchActionButtons({
  state,
  pending,
  onPause,
  onResume,
  onCancel,
}: Props) {
  const waitingToPause = state === "pause_requested";
  const cancelling = state === "cancel_requested" || pending === "cancel";
  return (
    <div className="flex shrink-0 items-center gap-2">
      {(state === "running" || waitingToPause) && (
        <Button
          size="sm"
          variant="outline"
          className="border-violet-400/70 text-violet-200 hover:bg-violet-500/10 hover:text-white"
          disabled={!!pending || waitingToPause}
          onClick={onPause}
        >
          {waitingToPause ? (
            <LoaderCircle className="mr-2 h-4 w-4 animate-spin" />
          ) : (
            <Pause className="mr-2 h-4 w-4" />
          )}
          {waitingToPause ? "Pausing…" : "Pause"}
        </Button>
      )}
      {state === "paused" && (
        <Button size="sm" onClick={onResume} disabled={!!pending}>
          {pending === "resume" ? (
            <LoaderCircle className="mr-2 h-4 w-4 animate-spin" />
          ) : (
            <Play className="mr-2 h-4 w-4" />
          )}
          {pending === "resume" ? "Resuming…" : "Resume"}
        </Button>
      )}
      {state !== "cancel_requested" && (
        <Button size="sm" variant="destructive" disabled={!!pending} onClick={onCancel}>
          {cancelling ? (
            <LoaderCircle className="mr-2 h-4 w-4 animate-spin" />
          ) : (
            <Square className="mr-2 h-4 w-4" />
          )}
          {cancelling ? "Cancelling…" : "Cancel"}
        </Button>
      )}
      {state === "cancel_requested" && (
        <Button size="sm" variant="destructive" disabled>
          <LoaderCircle className="mr-2 h-4 w-4 animate-spin" />
          Cancelling…
        </Button>
      )}
    </div>
  );
}
