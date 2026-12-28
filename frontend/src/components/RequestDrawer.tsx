import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import clsx from "clsx";
import { ArrowRight, CircleCheck, MessageSquareText, Send, XCircle } from "lucide-react";
import { useEffect, useState } from "react";
import { toast } from "sonner";

import { api } from "../lib/api";
import { formatDateTime, REQUEST_LABEL } from "../lib/format";
import type { ChangeRequest, Snapshot } from "../lib/types";
import { AvailabilityBadge, CountryCode, RequestTypeLabel, StatusBadge } from "./domain";
import { Button, ErrorState, PackPill, Skeleton } from "./ui";
import { Drawer } from "./ui/overlay";

/** What the country looks like now, and what it would look like if approved. */
function comparison(r: ChangeRequest): { before: Snapshot; after: Snapshot; beforeTitle: string; afterTitle: string } | null {
  if (r.applied_changes) return { ...r.applied_changes, beforeTitle: "Before", afterTitle: "After approval" };
  if (!r.current) return null;
  const before: Snapshot = { is_available: r.current.is_available, pack_sizes: r.current.pack_sizes.map((p) => p.label) };
  const requested = r.pack_sizes.map((p) => p.label);
  let after: Snapshot;
  if (r.type === "activate") after = { is_available: true, pack_sizes: requested.length ? requested : before.pack_sizes };
  else if (r.type === "deactivate") after = { ...before, is_available: false };
  else after = { ...before, pack_sizes: requested };
  return { before, after, beforeTitle: "Now", afterTitle: "If approved" };
}

function StateColumn({ title, s, other, highlight }: { title: string; s: Snapshot; other: Snapshot; highlight?: boolean }) {
  return (
    <div className={clsx("flex-1 rounded-xl border p-4", highlight ? "border-brand-200 bg-brand-50/50" : "border-ink-200 bg-white")}>
      <p className="text-[11px] font-semibold uppercase tracking-wider text-ink-400">{title}</p>
      <div className="mt-2.5"><AvailabilityBadge available={s.is_available} /></div>
      <div className="mt-3 flex flex-wrap gap-1.5">
        {s.pack_sizes.length === 0 && <span className="text-xs text-ink-400">No pack sizes</span>}
        {s.pack_sizes.map((l) => (
          <PackPill key={l} label={l} muted={!s.is_available}
            added={highlight && !other.pack_sizes.includes(l)} />
        ))}
        {highlight && other.pack_sizes.filter((l) => !s.pack_sizes.includes(l)).map((l) => <PackPill key={l} label={l} strike />)}
      </div>
    </div>
  );
}

export function RequestDrawer({ id, onClose, canReview }: { id: number | null; onClose: () => void; canReview: boolean }) {
  const qc = useQueryClient();
  const [remark, setRemark] = useState("");
  useEffect(() => setRemark(""), [id]);

  const q = useQuery({
    queryKey: ["requests", "detail", id],
    queryFn: () => api.get<ChangeRequest>(`/requests/${id}`),
    enabled: id !== null,
  });

  const decide = useMutation({
    mutationFn: (action: "approve" | "reject") =>
      api.post<ChangeRequest>(`/requests/${id}/${action}`, { remark: remark.trim() || null }),
    onSuccess: (r) => {
      ["requests", "availability", "public"].forEach((k) => qc.invalidateQueries({ queryKey: [k] }));
      qc.setQueryData(["requests", "detail", id], r);
      toast.success(r.status === "approved"
        ? `Approved: ${r.product.name} in ${r.country.name} is updated`
        : `Rejected request #${r.id}. ${r.country.name} keeps its current setup.`);
      onClose();
    },
    onError: (e) => {
      toast.error((e as Error).message);
      qc.invalidateQueries({ queryKey: ["requests"] });
    },
  });

  const r = q.data;
  const cmp = r ? comparison(r) : null;
  const pending = r?.status === "pending";

  return (
    <Drawer open={id !== null} onClose={onClose}
      title={r ? <>Request #{r.id} · {REQUEST_LABEL[r.type]}</> : "Request"}
      subtitle={r && <span className="inline-flex items-center gap-2"><StatusBadge status={r.status} /> sent {formatDateTime(r.created_at)}</span>}
      footer={canReview && pending ? (
        <div className="space-y-3">
          <div>
            <label htmlFor="remark" className="label">Remark <span className="font-normal text-ink-400">(optional, shown to {r.country.name} admin)</span></label>
            <textarea id="remark" rows={2} maxLength={500} value={remark} onChange={(e) => setRemark(e.target.value)}
              className="input resize-none" placeholder="e.g. Approved for the Q1 range, or why it's rejected" />
          </div>
          <div className="flex justify-end gap-2">
            <Button variant="danger" icon={XCircle} loading={decide.isPending && decide.variables === "reject"}
              disabled={decide.isPending} onClick={() => decide.mutate("reject")}>Reject</Button>
            <Button variant="success" icon={CircleCheck} loading={decide.isPending && decide.variables === "approve"}
              disabled={decide.isPending || r.product.deleted} onClick={() => decide.mutate("approve")}>Approve</Button>
          </div>
        </div>
      ) : undefined}>
      {q.isError ? <ErrorState message={(q.error as Error).message} onRetry={() => q.refetch()} />
        : !r ? <div className="space-y-4"><Skeleton className="h-20 w-full" /><Skeleton className="h-32 w-full" /><Skeleton className="h-24 w-full" /></div>
        : (
          <div className="space-y-6">
            <section className="rounded-xl border border-ink-200 p-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="font-semibold text-ink-900">{r.product.name}{r.product.deleted && <span className="ml-2 text-xs font-medium text-rose-600">(deleted)</span>}</p>
                  <p className="sku">SKU {r.product.sku}</p>
                </div>
                <span className="inline-flex items-center gap-1.5 text-sm font-medium text-ink-700"><CountryCode code={r.country.code} />{r.country.name}</span>
              </div>
              <dl className="mt-4 grid grid-cols-2 gap-x-4 gap-y-3 border-t border-ink-100 pt-4 text-sm">
                <div><dt className="text-xs text-ink-500">Change</dt><dd className="mt-0.5"><RequestTypeLabel type={r.type} /></dd></div>
                <div><dt className="text-xs text-ink-500">Requested by</dt><dd className="mt-0.5 text-ink-800">{r.requested_by.full_name}</dd></div>
              </dl>
              {r.note && (
                <p className="mt-4 flex gap-2 rounded-lg bg-ink-50 px-3 py-2.5 text-sm text-ink-700">
                  <MessageSquareText className="mt-0.5 h-4 w-4 shrink-0 text-ink-400" />“{r.note}”
                </p>
              )}
            </section>

            {cmp && (
              <section>
                <h3 className="mb-2.5 text-sm font-semibold text-ink-900">{r.status === "approved" ? "What changed" : `${r.country.name} catalogue`}</h3>
                <div className="flex flex-col items-stretch gap-2 sm:flex-row sm:items-center">
                  <StateColumn title={cmp.beforeTitle} s={cmp.before} other={cmp.after} />
                  <ArrowRight className="mx-auto h-4 w-4 shrink-0 rotate-90 text-ink-400 sm:rotate-0" />
                  <StateColumn title={cmp.afterTitle} s={cmp.after} other={cmp.before} highlight />
                </div>
                {pending && <p className="mt-2 text-xs text-ink-500">Nothing changes until the request is approved.</p>}
              </section>
            )}
            {r.status === "rejected" && r.pack_sizes.length > 0 && (
              <section>
                <h3 className="mb-2.5 text-sm font-semibold text-ink-900">Requested pack sizes</h3>
                <div className="flex flex-wrap gap-1.5">{r.pack_sizes.map((p) => <PackPill key={p.id} label={p.label} />)}</div>
              </section>
            )}

            {r.review_remark && !pending && (
              <section className={clsx("rounded-xl border p-4", r.status === "rejected" ? "border-rose-200 bg-rose-50/60" : "border-emerald-200 bg-emerald-50/60")}>
                <p className="text-xs font-semibold text-ink-600">Remark from {r.reviewed_by?.full_name}</p>
                <p className="mt-1 text-sm text-ink-800">{r.review_remark}</p>
              </section>
            )}

            <section>
              <h3 className="mb-3 text-sm font-semibold text-ink-900">History</h3>
              <ol className="relative space-y-4 border-l border-ink-200 pl-5">
                {r.events?.map((e) => {
                  const Icon = e.action === "submitted" ? Send : e.action === "approved" ? CircleCheck : XCircle;
                  return (
                    <li key={e.id} className="relative">
                      <span className={clsx("absolute -left-[31px] grid h-5 w-5 place-items-center rounded-full ring-4 ring-white",
                        e.action === "submitted" ? "bg-ink-100 text-ink-600" : e.action === "approved" ? "bg-emerald-100 text-emerald-700" : "bg-rose-100 text-rose-700")}>
                        <Icon className="h-3 w-3" />
                      </span>
                      <p className="text-sm text-ink-800"><span className="font-medium capitalize">{e.action}</span> by {e.actor.full_name}</p>
                      <p className="text-xs text-ink-500">{formatDateTime(e.created_at)}</p>
                      {e.remark && <p className="mt-1 text-sm text-ink-600">“{e.remark}”</p>}
                    </li>
                  );
                })}
              </ol>
            </section>
          </div>
        )}
    </Drawer>
  );
}
