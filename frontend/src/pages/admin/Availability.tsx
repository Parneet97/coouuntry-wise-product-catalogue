import { keepPreviousData, useQuery } from "@tanstack/react-query";
import clsx from "clsx";
import { Clock, Globe2, Search } from "lucide-react";
import { useState } from "react";

import { AvailabilityBadge, CountryCode, ProductStatusBadge } from "../../components/domain";
import { RequestDrawer } from "../../components/RequestDrawer";
import { EmptyState, ErrorState, PackPill, PageHeader, Pagination, Segmented, Skeleton } from "../../components/ui";
import { api } from "../../lib/api";
import { REQUEST_LABEL } from "../../lib/format";
import { useDebounced, useLookups } from "../../lib/hooks";
import type { CountryAvailability, Page, ProductWithAvailability } from "../../lib/types";

const PAGE_SIZE = 10;

export default function Availability() {
  const lookups = useLookups().data;
  const [countryId, setCountryId] = useState<number | 0>(0);
  const [search, setSearch] = useState("");
  const q = useDebounced(search.trim());
  const [categoryId, setCategoryId] = useState<number | "">("");
  const [page, setPage] = useState(1);
  const [openRequest, setOpenRequest] = useState<number | null>(null);

  const list = useQuery({
    queryKey: ["availability", countryId, q, categoryId, page],
    queryFn: () => api.get<Page<ProductWithAvailability>>("/availability", {
      country_id: countryId || undefined, search: q, category_id: categoryId, page, page_size: PAGE_SIZE,
    }),
    placeholderData: keepPreviousData,
  });

  const countries = lookups?.countries ?? [];
  const columns = countryId ? countries.filter((c) => c.id === countryId) : countries;

  return (
    <>
      <PageHeader title="Country availability"
        description="Each product's status and pack sizes per country. Changes arrive as requests from country admins." />

      <div className="card overflow-hidden">
        <div className="flex flex-col gap-3 border-b border-ink-100 p-4 lg:flex-row lg:items-center">
          <div className="overflow-x-auto">
            <Segmented value={countryId} onChange={(v) => { setCountryId(v); setPage(1); }}
              options={[{ value: 0, label: "All countries" }, ...countries.map((c) => ({ value: c.id, label: c.name }))]} />
          </div>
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
          : list.data.items.length === 0 ? <EmptyState icon={Globe2} title="No products match">Try a different search or category.</EmptyState>
          : (
            <div className={clsx("overflow-x-auto transition-opacity", list.isPlaceholderData && "opacity-60")}>
              <table className="w-full min-w-[820px]">
                <thead className="border-b border-ink-100 bg-ink-50/60">
                  <tr>
                    <th className="th w-[26%]">Product</th>
                    {columns.map((c) => (
                      <th key={c.id} className="th"><span className="inline-flex items-center gap-1.5"><CountryCode code={c.code} />{c.name}</span></th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-ink-100">
                  {list.data.items.map((p) => (
                    <tr key={p.id} className="align-top">
                      <td className="td">
                        <p className="font-medium text-ink-900">{p.name}</p>
                        <p className="sku">{p.sku}</p>
                        <div className="mt-2 flex items-center gap-2">
                          <ProductStatusBadge status={p.status} />
                          <span className="text-xs text-ink-400">{p.pack_sizes.map((s) => s.label).join(" · ")}</span>
                        </div>
                      </td>
                      {p.countries.map((c) => <Cell key={c.country_id} c={c} onOpen={setOpenRequest} inactive={p.status === "inactive"} />)}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        {list.data && <div className="border-t border-ink-100 px-4"><Pagination page={page} pageSize={PAGE_SIZE} total={list.data.total} onPage={setPage} noun="product" /></div>}
      </div>
      <p className="mt-3 text-xs text-ink-500">
        A product shows on a country's public page only when it is <strong className="font-medium">Active</strong> and <strong className="font-medium">Available</strong> there.
      </p>
      <RequestDrawer id={openRequest} onClose={() => setOpenRequest(null)} canReview />
    </>
  );
}

function Cell({ c, onOpen, inactive }: { c: CountryAvailability; onOpen: (id: number) => void; inactive: boolean }) {
  return (
    <td className={clsx("td", inactive && "opacity-60")}>
      <AvailabilityBadge available={c.is_available} />
      <div className="mt-2 flex flex-wrap gap-1">
        {c.pack_sizes.map((s) => <PackPill key={s.id} label={s.label} muted={!c.is_available} />)}
      </div>
      {c.pending_request_id && (
        <button onClick={() => onOpen(c.pending_request_id!)}
          className="mt-2 inline-flex items-center gap-1 rounded-md bg-amber-50 px-2 py-1 text-xs font-medium text-amber-800 ring-1 ring-inset ring-amber-200 transition hover:bg-amber-100">
          <Clock className="h-3 w-3" /> {REQUEST_LABEL[c.pending_request_type!]} · review
        </button>
      )}
    </td>
  );
}
