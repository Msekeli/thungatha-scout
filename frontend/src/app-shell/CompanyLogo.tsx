import { useState } from "react";

type Props = { name: string; logoUrl?: string | null };
const initials = (name: string) =>
  name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? "")
    .join("");

export function CompanyLogo({ name, logoUrl }: Props) {
  const [failed, setFailed] = useState(false);
  return (
    <div className="flex h-9 w-9 shrink-0 items-center justify-center overflow-hidden rounded-lg border border-white/80 bg-white text-xs font-semibold text-slate-700 shadow-sm">
      {logoUrl && !failed ? (
        <img
          src={logoUrl}
          alt={name + " logo"}
          className="h-full w-full object-contain p-1"
          loading="lazy"
          onError={() => setFailed(true)}
        />
      ) : (
        initials(name)
      )}
    </div>
  );
}
