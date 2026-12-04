import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

type Props = {
  dateRange: string;
  status: string;
  onDateRangeChange: (value: string) => void;
  onStatusChange: (value: string) => void;
};

const dates = [
  ["all", "All dates"],
  ["today", "Today"],
  ["yesterday", "Yesterday"],
  ["7", "Last 7 days"],
  ["30", "Last 30 days"],
];
const statuses = [
  "all",
  "queued",
  "running",
  "pause_requested",
  "paused",
  "cancel_requested",
  "cancelled",
  "succeeded",
  "partial",
  "failed",
  "interrupted",
];

export function ExtractionBatchReportFilters({
  dateRange,
  status,
  onDateRangeChange,
  onStatusChange,
}: Props) {
  return (
    <div className="flex flex-wrap items-center gap-2">
      <Select value={dateRange} onValueChange={onDateRangeChange}>
        <SelectTrigger aria-label="Filter reports by date" className="w-[160px]">
          <SelectValue placeholder="All dates" />
        </SelectTrigger>
        <SelectContent>
          {dates.map(([value, label]) => (
            <SelectItem key={value} value={value}>
              {label}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
      <Select value={status} onValueChange={onStatusChange}>
        <SelectTrigger aria-label="Filter reports by status" className="w-[180px]">
          <SelectValue placeholder="All statuses" />
        </SelectTrigger>
        <SelectContent>
          {statuses.map((value) => (
            <SelectItem key={value} value={value}>
              {value === "all" ? "All statuses" : value.replaceAll("_", " ")}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  );
}
