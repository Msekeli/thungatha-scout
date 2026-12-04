export function matchesReportDate(value: string | null, range: string): boolean {
  if (range === "all") return true;
  if (!value) return false;
  const date = new Date(value);
  const now = new Date();
  const start = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  if (range === "today") return date >= start;
  if (range === "yesterday") {
    const yesterday = new Date(start);
    yesterday.setDate(start.getDate() - 1);
    return date >= yesterday && date < start;
  }
  const cutoff = new Date(start);
  cutoff.setDate(start.getDate() - Number(range) + 1);
  return date >= cutoff;
}
