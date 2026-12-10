import type { ExtractionBatch } from "../api";

export function ExtractionBatchVacancyTotals({ batch }: { batch: ExtractionBatch }) {
  return (
    <p className="text-xs text-muted-foreground">
      {batch.vacancies_received} received · {batch.vacancies_inserted} inserted ·{" "}
      {batch.vacancies_unchanged} existing skipped · {batch.vacancies_excluded_freshness}{" "}
      freshness excluded
    </p>
  );
}
