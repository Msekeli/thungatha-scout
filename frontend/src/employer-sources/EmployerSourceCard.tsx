import { ExternalLink, Pencil } from "lucide-react";
import { Button } from "@/components/ui/button";
import type { EmployerSource } from "../api";
import { ADAPTER_LABELS } from "../shared-contracts/adapter-contracts";
import { CareerPageCrawlPreview } from "./CareerPageCrawlPreview";

type Props = {
  source: EmployerSource;
  saving: boolean;
  onEdit: (source: EmployerSource) => void;
  onActivate: (source: EmployerSource) => void;
};

export function EmployerSourceCard({ source, saving, onEdit, onActivate }: Props) {
  return (
    <div className="scout-company-source-card">
      <div className="min-w-0">
        <p className="text-xs font-semibold capitalize scout-company-heading">
          {ADAPTER_LABELS[source.adapter_key].label}
        </p>
        <a
          href={source.source_url}
          target="_blank"
          rel="noreferrer"
          className="mt-1 flex items-center gap-1 break-all text-xs scout-company-link"
        >
          {source.source_url}
          <ExternalLink className="h-3 w-3 shrink-0" />
        </a>
        <p className="mt-1 text-xs text-muted-foreground">
          {source.status ?? "discovered"} · permission {source.permission_status ?? "unknown"}
        </p>
        {source.discovery_preview && (
          <div className="mt-2 space-y-1 text-xs scout-company-muted">
            <p>{source.discovery_preview.total_vacancies} vacancies discovered (preview only)</p>
            {source.discovery_preview.jobs.slice(0, 5).map((job) => (
              <p key={job.id} className="truncate" title={job.title}>
                •{" "}
                {job.absolute_url ? (
                  <a href={job.absolute_url} target="_blank" rel="noreferrer">
                    {job.title}
                  </a>
                ) : (
                  job.title
                )}
              </p>
            ))}
            <CareerPageCrawlPreview preview={source.discovery_preview} />
          </div>
        )}
      </div>
      <div className="flex shrink-0 gap-2">
        {source.status !== "verified" && (
          <Button
            type="button"
            size="sm"
            disabled={saving}
            onClick={() => onActivate(source)}
          >
            Activate
          </Button>
        )}
        <Button
          type="button"
          size="sm"
          variant="outline"
          disabled={saving}
          onClick={() => onEdit(source)}
        >
          <Pencil className="mr-1.5 h-3.5 w-3.5" /> Edit URL
        </Button>
      </div>
    </div>
  );
}
