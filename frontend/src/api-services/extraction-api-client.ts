import { request } from "./scout-http-client";
import type { ExtractionRun } from "../shared-contracts/vacancy-contracts";
import type { ExtractionBatch } from "../shared-contracts/extraction-batch-contracts";

export const extractionApiClient = {
  previewSource: (sourceId: string) =>
    request<{
      outcome: string;
      complete: boolean;
      detail: string | null;
      discovery_preview: {
        total_vacancies: number;
        jobs: { id: string | number; title: string }[];
      };
    }>("/api/v1/sources/" + sourceId + "/preview", { method: "POST" }),

  extractSource: (sourceId: string) =>
    request<ExtractionRun>(`/api/v1/sources/${sourceId}/extract`, {
      method: "POST",
    }),

  listExtractionRuns: (sourceId: string) =>
    request<ExtractionRun[]>(`/api/v1/sources/${sourceId}/extraction-runs`),

  listAllExtractionRuns: () => request<ExtractionRun[]>("/api/v1/extraction-runs"),

  startExtractionBatch: (key: string) =>
    request<ExtractionBatch>("/api/v1/extraction-batches", {
      method: "POST",
      headers: { "Idempotency-Key": key },
    }),

  listExtractionBatches: () =>
    request<ExtractionBatch[]>("/api/v1/extraction-batches?limit=50"),

  getCurrentExtractionBatch: () =>
    request<ExtractionBatch | null>("/api/v1/extraction-batches/current"),

  getExtractionBatch: (id: string) => request<ExtractionBatch>(`/api/v1/extraction-batches/${id}`),

  pauseExtractionBatch: (id: string) =>
    request<ExtractionBatch>(`/api/v1/extraction-batches/${id}/pause`, { method: "POST" }),

  resumeExtractionBatch: (id: string) =>
    request<ExtractionBatch>(`/api/v1/extraction-batches/${id}/resume`, { method: "POST" }),

  cancelExtractionBatch: (id: string) =>
    request<ExtractionBatch>(`/api/v1/extraction-batches/${id}/cancel`, { method: "POST" }),
};
