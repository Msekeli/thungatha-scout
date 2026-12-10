import { useCallback, useRef, useState } from "react";
import { scoutApi } from "./api";
import { isExtractionBatchActive, useExtractionBatchPolling } from "./useExtractionBatchPolling";

type Options = {
  setExtracting: (value: boolean) => void;
  loadWorkspace: () => Promise<void>;
  onError: (message: string) => void;
  onNotice: (message: string) => void;
};

export function useExtractionBatchOperations(options: Options) {
  const { onError } = options;
  const { batch, applyBatch, loading } = useExtractionBatchPolling(options);
  const [actionPending, setActionPending] = useState<string | null>(null);
  const startInFlight = useRef(false);

  const startBatch = useCallback(async () => {
    if (startInFlight.current || (batch && isExtractionBatchActive(batch))) return;
    startInFlight.current = true;
    setActionPending("start");
    try {
      if (batch && isExtractionBatchActive(batch)) return;
      await applyBatch(await scoutApi.startExtractionBatch(crypto.randomUUID()));
    } catch (error) {
      try {
        const current = await scoutApi.getCurrentExtractionBatch();
        if (current && isExtractionBatchActive(current)) {
          await applyBatch(current);
          return;
        }
      } catch {
        // Preserve the original start error if active-run recovery also fails.
      }
      onError(error instanceof Error ? error.message : "Could not start extraction.");
    } finally {
      startInFlight.current = false;
      setActionPending(null);
    }
  }, [applyBatch, batch, onError]);

  const runAction = useCallback(
    async (action: "pause" | "resume" | "cancel") => {
      if (!batch) return;
      setActionPending(action);
      try {
        const next =
          action === "pause"
            ? await scoutApi.pauseExtractionBatch(batch.id)
            : action === "resume"
              ? await scoutApi.resumeExtractionBatch(batch.id)
              : await scoutApi.cancelExtractionBatch(batch.id);
        await applyBatch(next);
      } catch (error) {
        onError(error instanceof Error ? error.message : `Could not ${action} extraction.`);
      } finally {
        setActionPending(null);
      }
    },
    [applyBatch, batch, onError],
  );

  return {
    batch,
    batchLoading: loading,
    batchActive: Boolean(batch && isExtractionBatchActive(batch)),
    actionPending,
    startBatch,
    pauseBatch: () => runAction("pause"),
    resumeBatch: () => runAction("resume"),
    cancelBatch: () => runAction("cancel"),
  };
}
