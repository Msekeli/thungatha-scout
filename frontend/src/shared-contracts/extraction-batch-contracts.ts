export type ExtractionBatchState =
  | "queued"
  | "running"
  | "pause_requested"
  | "paused"
  | "cancel_requested"
  | "cancelled"
  | "succeeded"
  | "partial"
  | "failed"
  | "interrupted";

export type ExtractionBatchSourceProgress = {
  source_id: string;
  employer_name: string;
  adapter_key: string;
  source_url: string;
  current_stage: string | null;
  status: string;
  jobs_received: number | null;
  jobs_inserted: number | null;
  jobs_updated: number | null;
  jobs_unchanged: number | null;
  jobs_excluded_freshness: number | null;
  diagnostics: Record<string, unknown> | null;
  detail: string | null;
  started_at: string | null;
  finished_at: string | null;
};

export type ExtractionBatch = {
  id: string;
  state: ExtractionBatchState;
  created_at: string;
  source_snapshot: { id: string; adapter_key: string }[];
  source_count: number;
  completed_sources: number;
  successful_sources: number;
  failed_sources: number;
  vacancies_received: number;
  vacancies_inserted: number;
  vacancies_updated: number;
  vacancies_unchanged: number;
  vacancies_excluded_freshness: number;
  vacancies_added: number;
  vacancies_missing: number;
  baseline_sources: number;
  current_source_id: string | null;
  current_stage: string | null;
  detail: string | null;
  started_at: string | null;
  finished_at: string | null;
  heartbeat_at: string | null;
  source_progress: ExtractionBatchSourceProgress[];
};
