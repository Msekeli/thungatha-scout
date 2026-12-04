import { useCallback, useEffect, useRef, useState } from "react";
import { scoutApi } from "./api";
import type { ExtractionBatch } from "./api";

const activeStates = ["queued", "running", "pause_requested", "paused", "cancel_requested"];

export const isExtractionBatchActive = (batch: ExtractionBatch) =>
  activeStates.includes(batch.state);

type Options = {
  setExtracting: (value: boolean) => void;
  loadWorkspace: () => Promise<void>;
  onError: (message: string) => void;
  onNotice: (message: string) => void;
};

export function useExtractionBatchPolling(options: Options) {
  const { setExtracting, loadWorkspace, onError, onNotice } = options;
  const [batch, setBatch] = useState<ExtractionBatch | null>(null);
  const [loading, setLoading] = useState(true);
  const completedId = useRef<string | null>(null);

  const applyBatch = useCallback(
    async (next: ExtractionBatch) => {
      setBatch(next);
      setExtracting(isExtractionBatchActive(next) && next.state !== "paused");
      if (!isExtractionBatchActive(next) && completedId.current !== next.id) {
        completedId.current = next.id;
        await loadWorkspace();
        onNotice(
          `Run ${next.state}: ${next.successful_sources}/${next.source_count} sources succeeded; ` +
            `${next.vacancies_added} added, ${next.vacancies_updated} updated, ` +
            `${next.vacancies_unchanged} unchanged; ${next.vacancies_excluded_freshness} excluded by freshness, ` +
            `${next.vacancies_missing} missing.`,
        );
      }
    },
    [loadWorkspace, onNotice, setExtracting],
  );

  useEffect(() => {
    let mounted = true;
    const timeout = window.setTimeout(() => {
      if (mounted) {
        setLoading(false);
        setExtracting(false);
      }
    }, 5000);
    scoutApi
      .getCurrentExtractionBatch()
      .then((current) => {
        if (!mounted) return;
        setLoading(false);
        if (!current) {
          setBatch(null);
          setExtracting(false);
          return;
        }
        setBatch(current);
        setExtracting(isExtractionBatchActive(current) && current.state !== "paused");
      })
      .catch((error) => {
        if (mounted) {
          setLoading(false);
          setExtracting(false);
          onError(error instanceof Error ? error.message : "Could not load run status.");
        }
      })
      .finally(() => window.clearTimeout(timeout));
    return () => {
      mounted = false;
      window.clearTimeout(timeout);
    };
  }, [onError, setExtracting]);

  useEffect(() => {
    if (!batch || !isExtractionBatchActive(batch)) return;
    const poll = async () => {
      try {
        await applyBatch(await scoutApi.getExtractionBatch(batch.id));
      } catch (error) {
        onError(error instanceof Error ? error.message : "Could not refresh run status.");
      }
    };
    const timer = window.setInterval(() => void poll(), 2000);
    return () => window.clearInterval(timer);
  }, [batch?.id, batch?.state, applyBatch, onError]);

  return { batch, applyBatch, loading };
}
