export function extractionBatchProgressPercent(completed: number, total: number): number {
  if (total <= 0) return 0;
  const bounded = Math.min(Math.max(completed, 0), total);
  return Math.round((bounded / total) * 100);
}
