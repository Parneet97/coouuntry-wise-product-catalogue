import clsx from "clsx";
import { ChevronLeft, ChevronRight, Loader2, LucideIcon } from "lucide-react";
import { ButtonHTMLAttributes, forwardRef, ReactNode } from "react";

export { clsx as cn };

// ── Button ──────────────────────────────────────────────────────────────────
type Variant = "primary" | "secondary" | "ghost" | "danger" | "success";
const VARIANTS: Record<Variant, string> = {
  primary: "bg-brand-800 text-white hover:bg-brand-900 shadow-sm",
  secondary: "bg-white text-ink-800 border border-ink-200 hover:bg-ink-50 hover:border-ink-300 shadow-sm",
  ghost: "text-ink-600 hover:bg-ink-100 hover:text-ink-900",
  danger: "bg-rose-600 text-white hover:bg-rose-700 shadow-sm",
  success: "bg-emerald-600 text-white hover:bg-emerald-700 shadow-sm",
};

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  size?: "sm" | "md";
  loading?: boolean;
  icon?: LucideIcon;
}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  { variant = "secondary", size = "md", loading, icon: Icon, className, children, disabled, ...rest }, ref,
) {
  return (
    <button
      ref={ref}
      disabled={disabled || loading}
      className={clsx(
        "inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-lg font-medium transition",
        "disabled:cursor-not-allowed disabled:opacity-60",
        size === "sm" ? "h-8 px-3 text-[13px]" : "h-10 px-4 text-sm",
        VARIANTS[variant], className,
      )}
      {...rest}
    >
      {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : Icon ? <Icon className="h-4 w-4" /> : null}
      {children}
    </button>
  );
});

// ── Badge ───────────────────────────────────────────────────────────────────
type Tone = "neutral" | "green" | "amber" | "red" | "blue" | "brand";
const TONES: Record<Tone, string> = {
  neutral: "bg-ink-100 text-ink-700 ring-ink-200",
  green: "bg-emerald-50 text-emerald-700 ring-emerald-200",
  amber: "bg-amber-50 text-amber-800 ring-amber-200",
  red: "bg-rose-50 text-rose-700 ring-rose-200",
  blue: "bg-sky-50 text-sky-700 ring-sky-200",
  brand: "bg-brand-50 text-brand-800 ring-brand-200",
};

export function Badge({ tone = "neutral", dot, children, className }:
  { tone?: Tone; dot?: boolean; children: ReactNode; className?: string }) {
  return (
    <span className={clsx("inline-flex items-center gap-1.5 whitespace-nowrap rounded-full px-2 py-0.5 text-xs font-medium ring-1 ring-inset", TONES[tone], className)}>
      {dot && <span className="h-1.5 w-1.5 rounded-full bg-current opacity-80" />}
      {children}
    </span>
  );
}

export function PackPill({ label, muted, strike, added }: { label: string; muted?: boolean; strike?: boolean; added?: boolean }) {
  return (
    <span className={clsx(
      "inline-flex h-6 items-center rounded-md border px-2 text-xs font-medium tabular-nums",
      added ? "border-emerald-300 bg-emerald-50 text-emerald-800"
        : strike ? "border-rose-200 bg-rose-50 text-rose-700 line-through decoration-rose-400"
        : muted ? "border-dashed border-ink-300 text-ink-500" : "border-ink-200 bg-white text-ink-700",
    )}>{label}</span>
  );
}

// ── Form field ──────────────────────────────────────────────────────────────
export function Field({ label, htmlFor, error, hint, optional, children }:
  { label: string; htmlFor?: string; error?: string; hint?: string; optional?: boolean; children: ReactNode }) {
  return (
    <div>
      <label htmlFor={htmlFor} className="label">
        {label}{optional && <span className="ml-1 font-normal text-ink-400">(optional)</span>}
      </label>
      {children}
      {error ? <p className="mt-1.5 text-xs text-rose-600" role="alert">{error}</p>
        : hint ? <p className="mt-1.5 text-xs text-ink-500">{hint}</p> : null}
    </div>
  );
}

// ── States ──────────────────────────────────────────────────────────────────
export function Spinner({ className }: { className?: string }) {
  return <Loader2 className={clsx("animate-spin text-ink-400", className ?? "h-5 w-5")} />;
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={clsx("animate-pulse rounded-md bg-ink-200/60", className)} />;
}

export function EmptyState({ icon: Icon, title, children, action }:
  { icon: LucideIcon; title: string; children?: ReactNode; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-center px-6 py-14 text-center">
      <div className="mb-4 grid h-12 w-12 place-items-center rounded-full bg-ink-100 text-ink-500">
        <Icon className="h-5 w-5" />
      </div>
      <h3 className="text-sm font-semibold text-ink-900">{title}</h3>
      {children && <p className="mt-1 max-w-sm text-sm text-ink-500">{children}</p>}
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div className="flex flex-col items-center px-6 py-14 text-center">
      <p className="text-sm font-medium text-rose-700">{message}</p>
      {onRetry && <Button size="sm" className="mt-4" onClick={onRetry}>Try again</Button>}
    </div>
  );
}

// ── Pagination ──────────────────────────────────────────────────────────────
export function Pagination({ page, pageSize, total, onPage, noun = "result" }:
  { page: number; pageSize: number; total: number; onPage: (p: number) => void; noun?: string }) {
  const pages = Math.max(1, Math.ceil(total / pageSize));
  if (total === 0) return null;
  const from = (page - 1) * pageSize + 1;
  const to = Math.min(total, page * pageSize);
  return (
    <div className="flex items-center justify-between gap-4 px-1 py-3 text-sm text-ink-500">
      <span>
        <span className="font-medium text-ink-800 tabular-nums">{from}–{to}</span> of{" "}
        <span className="font-medium text-ink-800 tabular-nums">{total}</span> {total === 1 ? noun : `${noun}s`}
      </span>
      {pages > 1 && (
        <div className="flex items-center gap-1">
          <Button size="sm" variant="ghost" icon={ChevronLeft} disabled={page <= 1} onClick={() => onPage(page - 1)} aria-label="Previous page" />
          <span className="px-2 tabular-nums">Page {page} of {pages}</span>
          <Button size="sm" variant="ghost" icon={ChevronRight} disabled={page >= pages} onClick={() => onPage(page + 1)} aria-label="Next page" />
        </div>
      )}
    </div>
  );
}

// ── Segmented control ───────────────────────────────────────────────────────
export function Segmented<T extends string | number>({ value, options, onChange, size = "md" }:
  { value: T; options: { value: T; label: ReactNode; count?: number }[]; onChange: (v: T) => void; size?: "sm" | "md" }) {
  return (
    <div role="tablist" className="inline-flex rounded-lg border border-ink-200 bg-ink-100/70 p-0.5">
      {options.map((o) => {
        const active = o.value === value;
        return (
          <button
            key={String(o.value)}
            role="tab"
            aria-selected={active}
            onClick={() => onChange(o.value)}
            className={clsx(
              "inline-flex items-center gap-1.5 rounded-md font-medium transition",
              size === "sm" ? "h-7 px-2.5 text-xs" : "h-8 px-3 text-sm",
              active ? "bg-white text-ink-900 shadow-sm" : "text-ink-500 hover:text-ink-800",
            )}
          >
            {o.label}
            {o.count !== undefined && (
              <span className={clsx("rounded-full px-1.5 text-[11px] tabular-nums",
                active ? "bg-brand-100 text-brand-800" : "bg-ink-200/70 text-ink-600")}>{o.count}</span>
            )}
          </button>
        );
      })}
    </div>
  );
}

export function PageHeader({ title, description, actions }: { title: string; description?: ReactNode; actions?: ReactNode }) {
  return (
    <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <h1 className="text-[22px] font-semibold tracking-tight text-ink-900">{title}</h1>
        {description && <p className="mt-1 text-sm text-ink-500">{description}</p>}
      </div>
      {actions && <div className="flex shrink-0 items-center gap-2">{actions}</div>}
    </div>
  );
}
