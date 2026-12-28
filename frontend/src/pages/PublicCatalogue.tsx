import { keepPreviousData, useQuery } from "@tanstack/react-query";
import clsx from "clsx";
import { ArrowRight, LayoutDashboard, PackageSearch, Search, X } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { CountryCode } from "../components/domain";
import { Logo } from "../components/layout/Logo";
import { Button, EmptyState, ErrorState, PackPill, Pagination, Skeleton } from "../components/ui";
import { api } from "../lib/api";
import { homeFor, useAuth } from "../lib/auth";
import { useDebounced, useLookups } from "../lib/hooks";
import type { Country, Page, PublicProduct } from "../lib/types";

const PAGE_SIZE = 9;

export default function PublicCatalogue() {
  const { user } = useAuth();
  const lookups = useLookups();
  const [params, setParams] = useSearchParams();
  const countries = lookups.data?.countries ?? [];
  const code = (params.get("country") ?? countries[0]?.code ?? "").toUpperCase();
  const country = countries.find((c) => c.code === code);
  const categoryId = Number(params.get("category")) || undefined;
  const subcategoryId = Number(params.get("sub")) || undefined;
  const page = Number(params.get("page")) || 1;
  const [search, setSearch] = useState(params.get("q") ?? "");
  const debounced = useDebounced(search.trim());

  /** Update the URL (so a filtered view can be shared); any change resets to page 1. */
  const update = (patch: Record<string, string | number | undefined>, keepPage = false) => {
    const next = new URLSearchParams(params);
    for (const [k, v] of Object.entries(patch)) (v === undefined || v === "" ? next.delete(k) : next.set(k, String(v)));
    if (!keepPage) next.delete("page");
    setParams(next, { replace: true });
  };

  useEffect(() => {
    if ((params.get("q") ?? "") !== debounced) update({ q: debounced });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [debounced]);

  const products = useQuery({
    queryKey: ["public", code, debounced, categoryId, subcategoryId, page],
    queryFn: () => api.get<Page<PublicProduct> & { country: Country }>("/public/products", {
      country: code, search: debounced, category_id: categoryId, subcategory_id: subcategoryId, page, page_size: PAGE_SIZE,
    }),
    enabled: !!country,
    placeholderData: keepPreviousData,
  });

  const category = lookups.data?.categories.find((c) => c.id === categoryId);
  const filtered = !!(debounced || categoryId || subcategoryId);
  const clearAll = () => { setSearch(""); update({ q: undefined, category: undefined, sub: undefined }); };

  return (
    <div className="min-h-screen">
      {/* header + hero */}
      <div className="relative overflow-hidden bg-brand-950 text-white">
        <div aria-hidden className="pointer-events-none absolute inset-0 opacity-[0.07]"
          style={{ backgroundImage: "radial-gradient(circle at 1px 1px, #fff 1px, transparent 0)", backgroundSize: "22px 22px" }} />
        <div aria-hidden className="pointer-events-none absolute -right-24 -top-32 h-96 w-96 rounded-full bg-spice-400/20 blur-3xl" />
        <header className="relative mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <Link to="/"><Logo inverted /></Link>
          {user ? (
            <Link to={homeFor(user)} className="inline-flex items-center gap-2 rounded-lg bg-white/10 px-3.5 py-2 text-sm font-medium text-white ring-1 ring-white/15 transition hover:bg-white/15">
              <LayoutDashboard className="h-4 w-4" /> Dashboard
            </Link>
          ) : (
            <Link to="/login" className="inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-sm font-medium text-brand-100 transition hover:bg-white/10 hover:text-white">
              Admin sign in <ArrowRight className="h-4 w-4" />
            </Link>
          )}
        </header>

        <section className="relative mx-auto max-w-6xl px-4 pb-14 pt-10 sm:px-6 sm:pt-14">
          <p className="text-sm font-medium text-spice-300">Product catalogue</p>
          <h1 className="mt-2 max-w-2xl text-3xl font-semibold tracking-tight sm:text-[42px] sm:leading-[1.1]">
            What we sell in {country ? <span className="text-spice-300">{country.name}</span> : "your country"}
          </h1>
          <p className="mt-3 max-w-xl text-[15px] leading-relaxed text-brand-100/80">
            Rice, grains and spices, with the pack sizes on sale in each country. Choose a country to see its range.
          </p>

          <div className="mt-8 grid grid-cols-3 gap-2 sm:flex sm:flex-wrap" role="radiogroup" aria-label="Country">
            {lookups.isLoading && [0, 1, 2].map((i) => <Skeleton key={i} className="h-11 w-32 !bg-white/10" />)}
            {countries.map((c) => {
              const active = c.code === code;
              return (
                <button key={c.id} role="radio" aria-checked={active}
                  onClick={() => update({ country: c.code, sub: undefined, category: undefined })}
                  className={clsx("inline-flex h-11 items-center justify-center gap-2.5 rounded-xl px-3 text-sm font-semibold transition sm:px-4",
                    active ? "bg-white text-ink-900 shadow-lift" : "bg-white/[0.07] text-white ring-1 ring-white/15 hover:bg-white/[0.12]")}>
                  <CountryCode code={c.code} className={clsx("hidden sm:inline-grid", !active && "!bg-white/20")} />
                  {c.name}
                </button>
              );
            })}
          </div>
        </section>
      </div>

      {/* toolbar */}
      <div className="sticky top-0 z-20 border-b border-ink-200 bg-ink-50/90 backdrop-blur">
        <div className="mx-auto flex max-w-6xl flex-col gap-3 px-4 py-4 sm:px-6 md:flex-row md:items-center">
          <div className="relative md:w-72">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-400" />
            <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search products"
              aria-label="Search products" className="input h-10 pl-9 pr-9" maxLength={100} />
            {search && (
              <button onClick={() => setSearch("")} aria-label="Clear search"
                className="absolute right-2 top-1/2 -translate-y-1/2 rounded p-1 text-ink-400 hover:text-ink-700">
                <X className="h-3.5 w-3.5" />
              </button>
            )}
          </div>
          <div className="-mx-1 flex gap-1.5 overflow-x-auto px-1 pb-0.5">
            <Chip active={!categoryId} onClick={() => update({ category: undefined, sub: undefined })}>All categories</Chip>
            {lookups.data?.categories.map((c) => (
              <Chip key={c.id} active={c.id === categoryId} onClick={() => update({ category: c.id, sub: undefined })}>{c.name}</Chip>
            ))}
          </div>
        </div>
        {category && category.subcategories.length > 0 && (
          <div className="mx-auto -mt-1 flex max-w-6xl items-center gap-1.5 overflow-x-auto px-4 pb-3 sm:px-6">
            <span className="mr-1 text-xs font-medium text-ink-500">{category.name}:</span>
            <Chip small active={!subcategoryId} onClick={() => update({ sub: undefined })}>All</Chip>
            {category.subcategories.map((s) => (
              <Chip small key={s.id} active={s.id === subcategoryId} onClick={() => update({ sub: s.id })}>{s.name}</Chip>
            ))}
          </div>
        )}
      </div>

      {/* results */}
      <main className="mx-auto max-w-6xl px-4 pb-16 pt-6 sm:px-6">
        {lookups.isError || products.isError ? (
          <div className="card">
            <ErrorState message={((lookups.error ?? products.error) as Error).message}
              onRetry={() => (lookups.isError ? lookups.refetch() : products.refetch())} />
          </div>
        ) : lookups.data && !country ? (
          <div className="card">
            <EmptyState icon={PackageSearch} title="Unknown country"
              action={<Button size="sm" onClick={() => update({ country: countries[0]?.code })}>Show {countries[0]?.name}</Button>}>
              Choose one of the countries above.
            </EmptyState>
          </div>
        ) : !products.data || !country ? (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {Array.from({ length: 6 }).map((_, i) => <CardSkeleton key={i} />)}
          </div>
        ) : products.data.items.length === 0 ? (
          <div className="card">
            <EmptyState icon={PackageSearch}
              title={filtered ? "No products match your filters" : `No products available in ${country.name} yet`}
              action={filtered ? <Button size="sm" onClick={clearAll}>Clear filters</Button> : undefined}>
              {filtered ? "Try another search term or category." : "Check back soon, or choose another country."}
            </EmptyState>
          </div>
        ) : (
          <>
            <p className="mb-4 text-sm text-ink-500" aria-live="polite">
              <span className="font-semibold text-ink-800 tabular-nums">{products.data.total}</span>{" "}
              {products.data.total === 1 ? "product" : "products"} available in {country.name}
            </p>
            <div className={clsx("grid gap-4 transition-opacity sm:grid-cols-2 lg:grid-cols-3", products.isPlaceholderData && "opacity-60")}>
              {products.data.items.map((p) => <ProductCard key={p.id} product={p} country={country.name} />)}
            </div>
            <div className="mt-4">
              <Pagination page={page} pageSize={PAGE_SIZE} total={products.data.total} noun="product"
                onPage={(p) => { update({ page: p }, true); window.scrollTo({ top: 0, behavior: "smooth" }); }} />
            </div>
          </>
        )}
      </main>

      <footer className="border-t border-ink-200 py-8 text-center text-xs text-ink-400">
        Prices and stock are confirmed by your local distributor.
      </footer>
    </div>
  );
}

function Chip({ active, small, onClick, children }: { active: boolean; small?: boolean; onClick: () => void; children: React.ReactNode }) {
  return (
    <button onClick={onClick} aria-pressed={active}
      className={clsx("shrink-0 rounded-full font-medium transition",
        small ? "h-7 px-3 text-xs" : "h-9 px-4 text-sm",
        active ? "bg-ink-900 text-white" : "bg-white text-ink-600 ring-1 ring-inset ring-ink-200 hover:text-ink-900 hover:ring-ink-300")}>
      {children}
    </button>
  );
}

function ProductCard({ product: p, country }: { product: PublicProduct; country: string }) {
  const spice = p.category.name.toLowerCase().includes("spice");
  return (
    <article className="card group flex flex-col p-5 transition hover:-translate-y-0.5 hover:shadow-lift">
      <div className="flex items-start justify-between gap-3">
        <p className="text-xs font-medium text-ink-500">
          {p.category.name}{p.subcategory && <><span className="mx-1.5 text-ink-300">/</span>{p.subcategory.name}</>}
        </p>
        <span aria-hidden className={clsx("h-2.5 w-2.5 shrink-0 rounded-full", spice ? "bg-spice-500" : "bg-brand-500")} />
      </div>
      <h2 className="mt-2 text-lg font-semibold tracking-tight text-ink-900">{p.name}</h2>
      <p className="sku mt-0.5">SKU {p.sku}</p>
      <p className="mt-3 flex-1 text-sm leading-relaxed text-ink-600">{p.description || "No description yet."}</p>
      <div className="mt-5 border-t border-dashed border-ink-200 pt-4">
        <p className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-ink-400">Pack sizes in {country}</p>
        <div className="flex flex-wrap gap-1.5">
          {p.pack_sizes.map((s) => <PackPill key={s.id} label={s.label} />)}
        </div>
      </div>
    </article>
  );
}

function CardSkeleton() {
  return (
    <div className="card p-5">
      <Skeleton className="h-3 w-28" />
      <Skeleton className="mt-3 h-5 w-40" />
      <Skeleton className="mt-2 h-3 w-24" />
      <Skeleton className="mt-4 h-3 w-full" />
      <Skeleton className="mt-2 h-3 w-4/5" />
      <div className="mt-6 flex gap-2"><Skeleton className="h-6 w-12" /><Skeleton className="h-6 w-12" /></div>
    </div>
  );
}
