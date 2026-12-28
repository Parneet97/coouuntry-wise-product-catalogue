import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import clsx from "clsx";
import { Package, Pencil, Plus, Search, Trash2 } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { ProductStatusBadge } from "../../components/domain";
import { Button, EmptyState, ErrorState, PackPill, PageHeader, Pagination, Segmented, Skeleton } from "../../components/ui";
import { ConfirmDialog } from "../../components/ui/overlay";
import { api } from "../../lib/api";
import { formatDate } from "../../lib/format";
import { useDebounced, useLookups } from "../../lib/hooks";
import type { Page, Product, ProductStatus } from "../../lib/types";
import { ProductForm } from "./ProductForm";

const PAGE_SIZE = 10;

export default function Products() {
  const qc = useQueryClient();
  const lookups = useLookups().data;
  const [search, setSearch] = useState("");
  const q = useDebounced(search.trim());
  const [categoryId, setCategoryId] = useState<number | "">("");
  const [status, setStatus] = useState<ProductStatus | "">("");
  const [page, setPage] = useState(1);
  const [editing, setEditing] = useState<Product | null>(null);
  const [formOpen, setFormOpen] = useState(false);
  const [deleting, setDeleting] = useState<Product | null>(null);

  const list = useQuery({
    queryKey: ["products", q, categoryId, status, page],
    queryFn: () => api.get<Page<Product>>("/products", { search: q, category_id: categoryId, status, page, page_size: PAGE_SIZE }),
    placeholderData: keepPreviousData,
  });

  const remove = useMutation({
    mutationFn: (p: Product) => api.del(`/products/${p.id}`),
    onSuccess: (_, p) => {
      ["products", "availability", "public", "requests"].forEach((k) => qc.invalidateQueries({ queryKey: [k] }));
      toast.success(`Deleted “${p.name}”`);
      setDeleting(null);
      if (list.data && list.data.items.length === 1 && page > 1) setPage(page - 1);
    },
    onError: (e) => toast.error((e as Error).message),
  });

  const open = (p: Product | null) => { setEditing(p); setFormOpen(true); };
  const filtersOn = !!(q || categoryId || status);

  return (
    <>
      <PageHeader title="Products" description="The master catalogue. Each country's range is set by approved requests."
        actions={<Button variant="primary" icon={Plus} onClick={() => open(null)}>New product</Button>} />

      <div className="card overflow-hidden">
        <div className="flex flex-col gap-3 border-b border-ink-100 p-4 md:flex-row md:items-center">
          <div className="relative md:w-72">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-400" />
            <input className="input pl-9" placeholder="Search name or SKU" value={search} aria-label="Search products"
              onChange={(e) => { setSearch(e.target.value); setPage(1); }} />
          </div>
          <select className="input md:w-52" value={categoryId} aria-label="Category"
            onChange={(e) => { setCategoryId(e.target.value ? Number(e.target.value) : ""); setPage(1); }}>
            <option value="">All categories</option>
            {lookups?.categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <div className="md:ml-auto">
            <Segmented size="sm" value={status} onChange={(s) => { setStatus(s); setPage(1); }}
              options={[{ value: "", label: "All" }, { value: "active", label: "Active" }, { value: "inactive", label: "Inactive" }]} />
          </div>
        </div>

        {list.isError ? <ErrorState message={(list.error as Error).message} onRetry={() => list.refetch()} />
          : !list.data ? <TableSkeleton />
          : list.data.items.length === 0 ? (
            <EmptyState icon={Package} title={filtersOn ? "No products match" : "No products yet"}
              action={!filtersOn && <Button variant="primary" icon={Plus} onClick={() => open(null)}>New product</Button>}>
              {filtersOn ? "Try a different search or filter." : "Create the first product in the master catalogue."}
            </EmptyState>
          ) : (
            <div className={clsx("overflow-x-auto transition-opacity", list.isPlaceholderData && "opacity-60")}>
              <table className="w-full min-w-[760px]">
                <thead className="border-b border-ink-100 bg-ink-50/60">
                  <tr><th className="th">Product</th><th className="th">Category</th><th className="th">Pack sizes</th>
                    <th className="th">Status</th><th className="th">Updated</th><th className="th w-24"><span className="sr-only">Actions</span></th></tr>
                </thead>
                <tbody className="divide-y divide-ink-100">
                  {list.data.items.map((p) => (
                    <tr key={p.id} className="group hover:bg-ink-50/50">
                      <td className="td">
                        <button onClick={() => open(p)} className="text-left font-medium text-ink-900 hover:text-brand-700">{p.name}</button>
                        <div className="sku">{p.sku}</div>
                      </td>
                      <td className="td text-ink-600">
                        {p.category.name}{p.subcategory && <span className="text-ink-400"> / {p.subcategory.name}</span>}
                      </td>
                      <td className="td"><div className="flex flex-wrap gap-1">{p.pack_sizes.map((s) => <PackPill key={s.id} label={s.label} />)}</div></td>
                      <td className="td"><ProductStatusBadge status={p.status} /></td>
                      <td className="td whitespace-nowrap text-ink-500">{formatDate(p.updated_at)}</td>
                      <td className="td">
                        <div className="flex justify-end gap-1 opacity-70 transition group-hover:opacity-100">
                          <Button size="sm" variant="ghost" icon={Pencil} onClick={() => open(p)} aria-label={`Edit ${p.name}`} />
                          <Button size="sm" variant="ghost" icon={Trash2} onClick={() => setDeleting(p)} aria-label={`Delete ${p.name}`}
                            className="hover:!bg-rose-50 hover:!text-rose-600" />
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        {list.data && <div className="border-t border-ink-100 px-4"><Pagination page={page} pageSize={PAGE_SIZE} total={list.data.total} onPage={setPage} noun="product" /></div>}
      </div>

      <ProductForm open={formOpen} product={editing} onClose={() => setFormOpen(false)} />
      <ConfirmDialog open={!!deleting} onClose={() => setDeleting(null)} title="Delete product?"
        confirmLabel="Delete product" loading={remove.isPending} onConfirm={() => deleting && remove.mutate(deleting)}>
        <strong className="font-medium text-ink-900">{deleting?.name}</strong> will be removed from the catalogue and from every
        country's public page. Its request history is kept, and any pending requests for it are closed.
      </ConfirmDialog>
    </>
  );
}

function TableSkeleton() {
  return (
    <div className="divide-y divide-ink-100">
      {Array.from({ length: 5 }).map((_, i) => (
        <div key={i} className="flex items-center gap-6 px-4 py-4">
          <div className="w-48 space-y-2"><Skeleton className="h-4 w-36" /><Skeleton className="h-3 w-24" /></div>
          <Skeleton className="h-4 w-28" /><Skeleton className="h-6 w-24" /><Skeleton className="h-5 w-16" />
        </div>
      ))}
    </div>
  );
}
