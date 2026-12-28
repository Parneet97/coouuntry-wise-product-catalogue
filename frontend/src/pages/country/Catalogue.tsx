import { keepPreviousData, useQuery } from "@tanstack/react-query";
import clsx from "clsx";
import { Boxes, CircleSlash, Clock, Layers, PackageCheck, Search } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";

import { AvailabilityBadge, ProductStatusBadge } from "../../components/domain";
import { Button, EmptyState, ErrorState, PackPill, PageHeader, Pagination, Segmented, Skeleton } from "../../components/ui";
import { api } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { REQUEST_LABEL } from "../../lib/format";
import { useDebounced, useLookups } from "../../lib/hooks";
import type { Page, ProductWithAvailability } from "../../lib/types";
import { RequestDraft, RequestModal } from "./RequestModal";

const PAGE_SIZE = 10;
type Filter = "all" | "available" | "unavailable";

export default function CountryCatalogue() {
  const { user } = useAuth();
  const lookups = useLookups().data;
  const [filter, setFilter] = useState<Filter>("all");
  const [search, setSearch] = useState("");
  const q = useDebounced(search.trim());
  const [categoryId, setCategoryId] = useState<number | "">("");
  const [page, setPage] = useState(1);
  const [draft, setDraft] = useState<RequestDraft | null>(null);
  const country = user!.country!;

  // the API keeps a Country Admin to their own country; no country_id is sent
  const list = useQuery({
    queryKey: ["availability", "mine", filter, q, categoryId, page],
    queryFn: () => api.get<Page<ProductWithAvailability>>("/availability", {
      available: filter === "all" ? undefined : filter === "available", search: q, category_id: categoryId, page, page_size: PAGE_SIZE,
    }),
    placeholderData: keepPreviousData,
  });
  const summary = useQuery({
    queryKey: ["availability", "mine", "summary"],
    queryFn: () => Promise.all([
      api.get<Page<ProductWithAvailability>>("/availability", { page_size: 1 }),
      api.get<Page<ProductWithAvailability>>("/availability", { available: true, page_size: 1 }),
    ]).then(([all, avail]) => ({ all: all.total, available: avail.total })),
  });

  return (
    <>
      <PageHeader title={`${country.name} catalogue`}
        description="Products in the master catalogue and whether your country sells them. Changes go to the Super Admin for approval."
        actions={<Link to={`/?country=${country.code}`} target="_blank"><Button size="sm">View public page</Button></Link>} />

      <div className="mb-6 grid grid-cols-3 gap-2 sm:gap-3">
        <Stat label="Available" value={summary.data?.available} icon={PackageCheck} />
        <Stat label="Not available" value={summary.data ? summary.data.all - summary.data.available : undefined} icon={CircleSlash} />
        <Stat label="In master catalogue" value={summary.data?.all} icon={Layers} />
      </div>

      <div className="card overflow-hidden">
        <div className="flex flex-col gap-3 border-b border-ink-100 p-4 lg:flex-row lg:items-center">
          <Segmented value={filter} onChange={(f) => { setFilter(f); setPage(1); }}
            options={[{ value: "all", label: "All" }, { value: "available", label: "Available" }, { value: "unavailable", label: "Unavailable" }]} />
          <div className="flex flex-1 flex-col gap-3 sm:flex-row lg:justify-end">
            <select className="input sm:w-48" value={categoryId} aria-label="Category"
              onChange={(e) => { setCategoryId(e.target.value ? Number(e.target.value) : ""); setPage(1); }}>
              <option value="">All categories</option>
              {lookups?.categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
            <div className="relative sm:w-60">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-400" />
              <input className="input pl-9" placeholder="Search name or SKU" value={search} aria-label="Search"
                onChange={(e) => { setSearch(e.target.value); setPage(1); }} />
            </div>
          </div>
        </div>

        {list.isError ? <ErrorState message={(list.error as Error).message} onRetry={() => list.refetch()} />
          : !list.data ? <div className="space-y-3 p-4">{Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-16 w-full" />)}</div>
          : list.data.items.length === 0 ? (
            <EmptyState icon={Boxes} title="No products here">
              {q || categoryId ? "Try a different search or category." : filter === "available" ? `Nothing is available in ${country.name} yet.` : "Every product is available in your country."}
            </EmptyState>
          ) : (
            <ul className={clsx("divide-y divide-ink-100 transition-opacity", list.isPlaceholderData && "opacity-60")}>
              {list.data.items.map((p) => {
                const st = p.countries[0]!;
                const pending = st.pending_request_id;
                return (
                  <li key={p.id} className="grid gap-4 px-5 py-4 md:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)_19rem] md:items-center">
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-medium text-ink-900">{p.name}</span>
                        {p.status === "inactive" && <ProductStatusBadge status="inactive" />}
                      </div>
                      <p className="sku">{p.sku} · {p.category.name}{p.subcategory && ` / ${p.subcategory.name}`}</p>
                    </div>
                    <div>
                      <AvailabilityBadge available={st.is_available} />
                      <div className="mt-1.5 flex flex-wrap gap-1">
                        {st.pack_sizes.length ? st.pack_sizes.map((s) => <PackPill key={s.id} label={s.label} muted={!st.is_available} />)
                          : <span className="text-xs text-ink-400">No pack sizes set</span>}
                      </div>
                    </div>
                    <div className="flex flex-wrap items-center gap-2 md:flex-nowrap md:justify-end">
                      {pending ? (
                        <Link to="/country/requests"
                          className="inline-flex items-center gap-1.5 rounded-lg bg-amber-50 px-3 py-1.5 text-xs font-medium text-amber-800 ring-1 ring-inset ring-amber-200 hover:bg-amber-100">
                          <Clock className="h-3.5 w-3.5" /> {REQUEST_LABEL[st.pending_request_type!]}: pending review
                        </Link>
                      ) : st.is_available ? (
                        <>
                          <Button size="sm" onClick={() => setDraft({ product: p, state: st, type: "change_pack_sizes" })}>Change pack sizes</Button>
                          <Button size="sm" variant="ghost" className="text-rose-600 hover:!bg-rose-50 hover:!text-rose-700"
                            onClick={() => setDraft({ product: p, state: st, type: "deactivate" })}>Make unavailable</Button>
                        </>
                      ) : (
                        <Button size="sm" variant="primary" onClick={() => setDraft({ product: p, state: st, type: "activate" })}>Request to sell</Button>
                      )}
                    </div>
                    {p.status === "inactive" && st.is_available && (
                      <p className="text-xs text-ink-500 md:col-span-3">Hidden from the public page: the Super Admin has set this product to Inactive.</p>
                    )}
                  </li>
                );
              })}
            </ul>
          )}
        {list.data && <div className="border-t border-ink-100 px-5"><Pagination page={page} pageSize={PAGE_SIZE} total={list.data.total} onPage={setPage} noun="product" /></div>}
      </div>

      <RequestModal draft={draft} onClose={() => setDraft(null)} />
    </>
  );
}

function Stat({ label, value, icon: Icon }: { label: string; value?: number; icon: typeof Layers }) {
  return (
    <div className="card flex items-center gap-4 p-3 sm:p-4">
      <div className="hidden h-10 w-10 shrink-0 place-items-center rounded-lg bg-brand-50 text-brand-700 sm:grid"><Icon className="h-5 w-5" /></div>
      <div>
        {value === undefined ? <Skeleton className="h-6 w-8" /> : <p className="text-xl font-semibold tabular-nums text-ink-900">{value}</p>}
        <p className="text-xs text-ink-500">{label}</p>
      </div>
    </div>
  );
}
