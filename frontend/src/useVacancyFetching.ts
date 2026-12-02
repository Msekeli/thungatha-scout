import { useExtractionBatchOperations } from "./useExtractionBatchOperations";

type Options = {
  setExtracting: (value: boolean) => void;
  loadWorkspace: () => Promise<void>;
  onError: (message: string) => void;
  onNotice: (message: string) => void;
};

export function useVacancyFetching(options: Options) {
  const batch = useExtractionBatchOperations(options);
  return { ...batch, fetchJobs: batch.startBatch };
}
