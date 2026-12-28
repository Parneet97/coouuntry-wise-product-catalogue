/** Small pieces that know about the catalogue's vocabulary. */
import clsx from "clsx";
import { Check, CircleCheck, CircleSlash, Clock, PackageCheck, PackageX, XCircle } from "lucide-react";

import { REQUEST_LABEL } from "../lib/format";
import type { PackSize, ProductStatus, RequestStatus, RequestType } from "../lib/types";
import { Badge } from "./ui";

export function StatusBadge({ status }: { status: RequestStatus }) {
  if (status === "pending") return <Badge tone="amber"><Clock className="h-3 w-3" />Pending</Badge>;
  if (status === "approved") return <Badge tone="green"><CircleCheck className="h-3 w-3" />Approved</Badge>;
  return <Badge tone="red"><XCircle className="h-3 w-3" />Rejected</Badge>;
}

export function ProductStatusBadge({ status }: { status: ProductStatus }) {
  return status === "active"
    ? <Badge tone="green" dot>Active</Badge>
    : <Badge tone="neutral" dot>Inactive</Badge>;
}

export function AvailabilityBadge({ available }: { available: boolean }) {
  return available
    ? <Badge tone="brand"><PackageCheck className="h-3 w-3" />Available</Badge>
    : <Badge tone="neutral"><PackageX className="h-3 w-3" />Unavailable</Badge>;
}

export function RequestTypeLabel({ type }: { type: RequestType }) {
  const Icon = type === "activate" ? PackageCheck : type === "deactivate" ? CircleSlash : Check;
  return (
    <span className="inline-flex items-center gap-1.5 text-sm text-ink-700">
      <Icon className={clsx("h-3.5 w-3.5", type === "activate" ? "text-brand-600" : type === "deactivate" ? "text-rose-500" : "text-sky-600")} />
      {REQUEST_LABEL[type]}
    </span>
  );
}

export function CountryCode({ code, className }: { code: string; className?: string }) {
  return (
    <span className={clsx("inline-grid h-5 min-w-[1.75rem] place-items-center rounded bg-ink-800 px-1 font-mono text-[10px] font-semibold tracking-wider text-white", className)}>
      {code}
    </span>
  );
}

/** Toggle chips for choosing pack sizes. `allowed` limits the choice (e.g. to a
 * product's master sizes); others are shown disabled so the full list is visible. */
export function PackSizePicker({ all, allowed, value, onChange, error, id }: {
  all: PackSize[]; allowed?: number[]; value: number[]; onChange: (ids: number[]) => void; error?: boolean; id?: string;
}) {
  const toggle = (sid: number) =>
    onChange(value.includes(sid) ? value.filter((v) => v !== sid) : [...value, sid].sort((a, b) => a - b));
  return (
    <div id={id} role="group" className="flex flex-wrap gap-2">
      {all.map((p) => {
        const on = value.includes(p.id);
        const disabled = allowed ? !allowed.includes(p.id) : false;
        return (
          <button
            key={p.id}
            type="button"
            role="checkbox"
            aria-checked={on}
            disabled={disabled}
            onClick={() => toggle(p.id)}
            title={disabled ? "This product is not made in this size" : undefined}
            className={clsx(
              "inline-flex h-9 items-center gap-1.5 rounded-lg border px-3 text-sm font-medium tabular-nums transition",
              disabled ? "cursor-not-allowed border-dashed border-ink-200 text-ink-300"
                : on ? "border-brand-600 bg-brand-50 text-brand-900 ring-2 ring-brand-600/15"
                : error ? "border-rose-300 text-ink-700 hover:border-rose-400"
                : "border-ink-200 bg-white text-ink-700 hover:border-ink-300 hover:bg-ink-50",
            )}
          >
            <span className={clsx("grid h-4 w-4 place-items-center rounded border transition",
              on ? "border-brand-600 bg-brand-600 text-white" : "border-ink-300 bg-white")}>
              {on && <Check className="h-3 w-3" strokeWidth={3} />}
            </span>
            {p.label}
          </button>
        );
      })}
    </div>
  );
}
