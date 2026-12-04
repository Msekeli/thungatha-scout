export const activeExtractionReportStates = [
  "queued",
  "running",
  "pause_requested",
  "paused",
  "cancel_requested",
];

export const extractionReportLabels: Record<string, string> = {
  queued: "Queued",
  running: "In progress",
  pause_requested: "Pausing",
  paused: "Paused",
  cancel_requested: "Cancelling",
  cancelled: "Cancelled",
  succeeded: "Completed",
  partial: "Completed with issues",
  failed: "Failed",
  interrupted: "Interrupted",
};

export const extractionReportStatusStyles: Record<string, string> = {
  running: "border-sky-500/40 text-sky-400",
  queued: "border-slate-500/40 text-slate-300",
  paused: "border-amber-500/40 text-amber-400",
  pause_requested: "border-amber-500/40 text-amber-400",
  cancel_requested: "border-amber-500/40 text-amber-400",
  succeeded: "border-emerald-500/40 text-emerald-400",
  partial: "border-amber-500/40 text-amber-400",
  failed: "border-red-500/40 text-red-400",
  interrupted: "border-red-500/40 text-red-400",
  cancelled: "border-slate-500/40 text-slate-300",
};
