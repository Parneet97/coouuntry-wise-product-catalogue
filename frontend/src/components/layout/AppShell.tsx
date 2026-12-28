import { useQuery } from "@tanstack/react-query";
import clsx from "clsx";
import { Boxes, ClipboardCheck, ExternalLink, Globe2, Inbox, LogOut, LucideIcon, Menu, Package, X } from "lucide-react";
import { ReactNode, useEffect, useState } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";

import { api } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { initials } from "../../lib/format";
import type { ChangeRequest, Page } from "../../lib/types";
import { CountryCode } from "../domain";
import { Logo } from "./Logo";

interface NavItem { to: string; label: string; icon: LucideIcon; badge?: number }

/** Pending requests, for the sidebar badge (Super Admin: all; Country Admin: theirs). */
function usePendingCount() {
  const { user } = useAuth();
  return useQuery({
    queryKey: ["requests", "pending-count", user?.id],
    queryFn: () => api.get<Page<ChangeRequest>>("/requests", { status: "pending", page_size: 1 }),
    select: (d) => d.total,
    enabled: !!user,
    refetchInterval: 30_000,
  }).data;
}

export function AppShell({ children }: { children: ReactNode }) {
  const { user, signOut } = useAuth();
  const pending = usePendingCount();
  const [open, setOpen] = useState(false);
  const location = useLocation();
  useEffect(() => setOpen(false), [location.pathname]);
  if (!user) return null;

  const nav: NavItem[] = user.role === "super_admin"
    ? [
      { to: "/admin/requests", label: "Review requests", icon: Inbox, badge: pending },
      { to: "/admin/products", label: "Products", icon: Package },
      { to: "/admin/availability", label: "Country availability", icon: Globe2 },
    ]
    : [
      { to: "/country/catalogue", label: `${user.country?.name} catalogue`, icon: Boxes },
      { to: "/country/requests", label: "My requests", icon: ClipboardCheck, badge: pending },
    ];

  const sidebar = (
    <div className="flex h-full flex-col">
      <div className="px-5 pb-6 pt-5"><Link to="/"><Logo inverted /></Link></div>
      <div className="px-3">
        <p className="px-3 pb-2 text-[11px] font-semibold uppercase tracking-wider text-brand-300/80">
          {user.role === "super_admin" ? "Super Admin" : "Country Admin"}
        </p>
        <nav className="space-y-0.5">
          {nav.map((n) => (
            <NavLink key={n.to} to={n.to}
              className={({ isActive }) => clsx(
                "group flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition",
                isActive ? "bg-white/10 text-white" : "text-brand-100/80 hover:bg-white/5 hover:text-white",
              )}>
              <n.icon className="h-4 w-4 opacity-90" />
              <span className="flex-1 truncate">{n.label}</span>
              {!!n.badge && (
                <span className="rounded-full bg-spice-400 px-1.5 py-px text-[11px] font-semibold tabular-nums text-ink-900">{n.badge}</span>
              )}
            </NavLink>
          ))}
        </nav>
      </div>
      <div className="mt-auto space-y-1 p-3">
        <Link to={user.country ? `/?country=${user.country.code}` : "/"} target="_blank"
          className="flex items-center gap-3 rounded-lg px-3 py-2 text-sm text-brand-100/70 transition hover:bg-white/5 hover:text-white">
          <ExternalLink className="h-4 w-4" /> View public catalogue
        </Link>
        <div className="flex items-center gap-3 rounded-xl bg-white/[0.06] p-3">
          <div className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-spice-400 text-xs font-bold text-ink-900">
            {initials(user.full_name)}
          </div>
          <div className="min-w-0 flex-1">
            <p className="flex items-center gap-1.5 truncate text-sm font-medium text-white">
              {user.full_name}{user.country && <CountryCode code={user.country.code} className="!bg-white/15" />}
            </p>
            <p className="truncate text-xs text-brand-200/70">{user.email}</p>
          </div>
          <button onClick={signOut} title="Sign out" aria-label="Sign out"
            className="rounded-md p-1.5 text-brand-200/80 transition hover:bg-white/10 hover:text-white">
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen lg:pl-64">
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 bg-brand-950 lg:block">{sidebar}</aside>

      {/* mobile top bar + drawer */}
      <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-ink-200 bg-white/90 px-4 backdrop-blur lg:hidden">
        <Logo />
        <button onClick={() => setOpen(true)} className="rounded-md p-2 text-ink-600 hover:bg-ink-100" aria-label="Open menu">
          <Menu className="h-5 w-5" />
        </button>
      </header>
      {open && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div className="absolute inset-0 animate-fade-in bg-ink-900/40" onClick={() => setOpen(false)} />
          <aside className="absolute inset-y-0 left-0 w-72 animate-pop-in bg-brand-950">
            <button onClick={() => setOpen(false)} className="absolute right-3 top-4 rounded-md p-1.5 text-brand-200 hover:bg-white/10" aria-label="Close menu">
              <X className="h-4 w-4" />
            </button>
            {sidebar}
          </aside>
        </div>
      )}

      <main className="mx-auto max-w-6xl px-4 py-6 sm:px-6 lg:px-10 lg:py-10">{children}</main>
    </div>
  );
}
