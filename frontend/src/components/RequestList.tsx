/** Request list used by both roles: the Super Admin review queue and the Country Admin's own requests. */
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import clsx from "clsx";
import { ChevronRight, Inbox, Search } from "lucide-react";
import { useState } from "react";

import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { timeAgo } from "../lib/format";
import { useDebounced, useLookups } from "../lib/hooks";
import type { ChangeRequest, Page, RequestStatus } from "../lib/types";
import { CountryCode, RequestTypeLabel, StatusBadge } from "./domain";
import { RequestDrawer } from "./RequestDrawer";
import { EmptyState, ErrorState, PackPill, Pagination, Segmented, Skeleton } from "./ui";

const PAGE_SIZE = 10;
type Tab = RequestStatus | "all";

function useCounts() {
  const statuses: RequestStatus[] = ["pending", "approved", "rejected"];
  const { user } = useAuth();
  return useQuery({
    queryKey: ["requests", "counts", user?.id],
    queryFn: async () => {
      const res = await Promise.all(statuses.map((s) => api.get<Page<ChangeRequest>>("/requests", { status: s, page_size: 1 })));
      return Object.fromEntries(statuses.map((s, i) => [s, res[i]!.total])) as Record<RequestStatus, number>;
    },
  });
}

export function RequestList({ reviewer }: { reviewer: boolean }) {
  const countries = useLookups().data?.countries ?? [];
  const [tab, setTab] = useState<Tab>(reviewer ? "pending" : "all");
  const [countryId, setCountryId] = useState<number | "">("");
  const [search, setSearch] = useState("");
  const q = useDebounced(search.trim());
  const [page, setPage] = useState(1);
  const [openId, setOpenId] = useState<number | null>(null);
  const counts = useCounts().data;

  const list = useQuery({
    queryKey: ["requests", "list", tab, countryId, q, page],
    queryFn: () => api.get<Page<ChangeRequest>>("/requests", {
      status: tab === "all" ? undefined : tab, country_id: countryId, search: q, page, page_size: PAGE_SIZE,
    }),
    placeholderData: keepPreviousData,
  });

  const total = counts ? counts.pending + counts.approved + counts.rejected : undefined;
  const tabs: { value: Tab; label: string; count?: number }[] = [
    { value: "pending", label: "Pending", count: counts?.pending },
    { value: "approved", label: "Approved", count: counts?.approved },
    { value: "rejected", label: "Rejected", count: counts?.rejected },
    { value: "all", label: "All", count: total },
  ];
  if (!reviewer) tabs.unshift(tabs.pop()!);    // country admins start on "All"

  const filtered = !!(q || countryId);

  return (
    <>
      <div className="card overflow-hidden">
        <div className="flex flex-col gap-3 border-b border-ink-100 p-4 lg:flex-row lg:items-center">
          <div className="overflow-x-auto"><Segmented value={tab} options={tabs} onChange={(t) => { setTab(t); setPage(1); }} /></div>
          <div className="flex flex-1 flex-col gap-3 sm:flex-row lg:justify-end">
            {reviewer && (
              <select className="input sm:w-44" value={countryId} aria-label="Country"
                onChange={(e) => { setCountryId(e.target.value ? Number(e.target.value) : ""); setPage(1); }}>
                <option value="">All countries</option>
                {countries.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select>
            )}
            <div className="relative sm:w-64">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-400" />
              <input className="input pl-9" placeholder="Search product or SKU" value={search} aria-label="Search requests"
                onChange={(e) => { setSearch(e.target.value); setPage(1); }} />
            </div>
          </div>
        </div>

        {list.isError ? <ErrorState message={(list.error as Error).message} onRetry={() => list.refetch()} />
          : !list.data ? (
            <div className="divide-y divide-ink-100">{Array.from({ length: 4 }).map((_, i) => (
              <div key={i} className="flex gap-6 px-5 py-4"><Skeleton className="h-10 w-56" /><Skeleton className="h-10 w-40" /><Skeleton className="ml-auto h-6 w-20" /></div>
            ))}</div>
          ) : list.data.items.length === 0 ? (
            <EmptyState icon={Inbox}
              title={filtered ? "No requests match" : tab === "pending" ? (reviewer ? "All caught up" : "No pending requests") : "No requests here yet"}>
              {filtered ? "Try a different search or country."
                : tab === "pending" && reviewer ? "New requests from country admins will appear here."
                : !reviewer ? "Ask for a change from your country catalogue. It appears here with its status." : undefined}
            </EmptyState>
          ) : (
            <ul className={clsx("divide-y divide-ink-100 transition-opacity", list.isPlaceholderData && "opacity-60")}>
              {list.data.items.map((r) => (
                <li key={r.id}>
                  <button onClick={() => setOpenId(r.id)}
                    className="group grid w-full grid-cols-1 gap-3 px-5 py-4 text-left transition hover:bg-ink-50/60 md:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)_7.5rem] md:items-center md:gap-6">
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="text-xs tabular-nums text-ink-400">#{r.id}</span>
                        <span className="truncate font-medium text-ink-900">{r.product.name}</span>
                        {reviewer && <CountryCode code={r.country.code} />}
                      </div>
                      <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1">
                        <RequestTypeLabel type={r.type} />
                        {r.pack_sizes.length > 0 && <span className="flex gap-1">{r.pack_sizes.map((p) => <PackPill key={p.id} label={p.label} />)}</span>}
                      </div>
                    </div>
                    <div className="min-w-0 text-sm">
                      {r.status === "rejected" && r.review_remark ? (
                        <p className="line-clamp-2 text-rose-700"><span className="font-medium">Remark:</span> {r.review_remark}</p>
                      ) : r.note ? <p className="line-clamp-2 text-ink-500">“{r.note}”</p> : <p className="text-ink-400">—</p>}
                      <p className="mt-0.5 text-xs text-ink-400">
                        {reviewer ? `${r.requested_by.full_name} · ` : ""}{timeAgo(r.created_at)}
                        {r.reviewed_at && ` · decided ${timeAgo(r.reviewed_at)}`}
                      </p>
                    </div>
                    <div className="flex items-center justify-between gap-3 md:justify-end">
                      <StatusBadge status={r.status} />
                      <ChevronRight className="h-4 w-4 text-ink-300 transition group-hover:translate-x-0.5 group-hover:text-ink-500" />
                    </div>
                  </button>
                </li>
              ))}
            </ul>
          )}
        {list.data && <div className="border-t border-ink-100 px-5"><Pagination page={page} pageSize={PAGE_SIZE} total={list.data.total} onPage={setPage} noun="request" /></div>}
      </div>
      <RequestDrawer id={openId} onClose={() => setOpenId(null)} canReview={reviewer} />
    </>
  );
}
