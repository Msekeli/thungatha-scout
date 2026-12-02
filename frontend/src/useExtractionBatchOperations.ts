import { useCallback, useEffect, useRef, useState } from "react";
import { scoutApi } from "./api";
import type { ExtractionBatch } from "./api";

const activeStates = ["queued", "running", "pause_requested", "paused", "cancel_requested"];
const isActive = (batch: ExtractionBatch) => activeStates.includes(batch.state);

type Options = {
  setExtracting: (value: boolean) => void;
  loadWorkspace: () => Promise<void>;
  onError: (message: string) => void;
  onNotice: (message: string) => void;
};

export function useExtractionBatchOperations(options: Options) {
  const { setExtracting, loadWorkspace, onError, onNotice } = options;
  const [batch, setBatch] = useState<ExtractionBatch | null>(null);
  const [actionPending, setActionPending] = useState<string | null>(null);
  const completedId = useRef<string | null>(null);

  const applyBatch = useCallback(
    async (next: ExtractionBatch) => {
      setBatch(next);
      setExtracting(isActive(next) && next.state !== "paused");
      if (!isActive(next) && completedId.current !== next.id) {
        completedId.current = next.id;
        await loadWorkspace();
        onNotice(
          `Run ${next.state}: ${next.successful_sources}/${next.source_count} sources succeeded; ` +
            `${next.vacancies_added} added, ${next.vacancies_missing} missing.`,
        );
      }
    },
    [loadWorkspace, onNotice, setExtracting],
  );

  useEffect(() => {
    let mounted = true;
    scoutApi
      .getCurrentExtractionBatch()
      .then((current) => {
        if (!mounted || !current) return;
        setBatch(current);
        setExtracting(isActive(current) && current.state !== "paused");
      })
      .catch((error) =>
        onError(error instanceof Error ? error.message : "Could not load run status."),
      );
    return () => {
      mounted = false;
    };
  }, [onError, setExtracting]);

  useEffect(() => {
    if (!batch || !isActive(batch)) return;
    const poll = async () => {
      try {
        const current = await scoutApi.getExtractionBatch(batch.id);
        await applyBatch(current);
      } catch (error) {
        onError(error instanceof Error ? error.message : "Could not refresh run status.");
      }
    };
    const timer = window.setInterval(() => void poll(), 2000);
    return () => window.clearInterval(timer);
  }, [batch?.id, batch?.state, applyBatch, onError]);

  const start = useCallback(async () => {
    setActionPending("start");
    try {
      await applyBatch(await scoutApi.startExtractionBatch(crypto.randomUUID()));
    } catch (error) {
      onError(error instanceof Error ? error.message : "Could not start extraction.");
    } finally {
      setActionPending(null);
    }
  }, [applyBatch, onError]);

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
    batchActive: Boolean(batch && isActive(batch)),
    actionPending,
    startBatch: start,
    pauseBatch: () => runAction("pause"),
    resumeBatch: () => runAction("resume"),
    cancelBatch: () => runAction("cancel"),
  };
}
