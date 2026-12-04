import type { Employer, EmployerSource, ExtractionBatch } from "../api";
import { ExtractionBatchControls } from "./ExtractionBatchControls";
import { OperationsExtractionActivityPanel } from "./OperationsExtractionActivityPanel";

type Props = {
  employers: Employer[];
  sources: EmployerSource[];
  running: boolean;
  onRunNow: () => void;
  batch: ExtractionBatch | null;
  batchLoading: boolean;
  batchActionPending: string | null;
  onPauseBatch: () => void;
  onResumeBatch: () => void;
  onCancelBatch: () => void;
  search: string;
  onSearchChange: (value: string) => void;
  status: string;
  onStatusChange: (value: string) => void;
};
export function OperationsExtractionView(props: Props) {
  const {
    employers,
    sources,
    running,
    onRunNow,
    batch,
    batchLoading,
    batchActionPending,
    onPauseBatch,
    onResumeBatch,
    onCancelBatch,
    search,
    onSearchChange,
    status,
    onStatusChange,
  } = props;
  return (
    <div className="flex min-h-0 flex-1 flex-col gap-3 overflow-hidden">
      <ExtractionBatchControls
        batch={batch}
        sourceCount={sources.length}
        loading={batchLoading}
        actionPending={batchActionPending}
        running={running}
        onStart={onRunNow}
        onPause={onPauseBatch}
        onResume={onResumeBatch}
        onCancel={onCancelBatch}
      />
      <OperationsExtractionActivityPanel
        batch={batch}
        employers={employers}
        sources={sources}
        loading={batchLoading}
        search={search}
        onSearchChange={onSearchChange}
        status={status}
        onStatusChange={onStatusChange}
      />
    </div>
  );
}
