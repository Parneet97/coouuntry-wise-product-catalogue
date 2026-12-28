import clsx from "clsx";

export function Logo({ inverted, className }: { inverted?: boolean; className?: string }) {
  return (
    <span className={clsx("inline-flex items-center gap-2.5", className)}>
      <svg viewBox="0 0 32 32" className="h-8 w-8 shrink-0" aria-hidden>
        <rect width="32" height="32" rx="8" fill={inverted ? "#fbbf24" : "#1f442e"} />
        <path d="M8 24C8 14.5 14 8 24.5 7.5 24.5 18 17.5 24 8 24Z" fill={inverted ? "#1a3827" : "#fbbf24"} />
        <path d="M8.5 23.5 18 14" stroke={inverted ? "#fbbf24" : "#1f442e"} strokeWidth="1.8" strokeLinecap="round" />
      </svg>
      <span className="leading-none">
        <span className={clsx("block text-[15px] font-semibold tracking-tight", inverted ? "text-white" : "text-ink-900")}>Product Catalogue</span>
        <span className={clsx("mt-0.5 block text-[11px] font-medium", inverted ? "text-brand-200" : "text-ink-500")}>Ghana · Kenya · Uganda</span>
      </span>
    </span>
  );
}
