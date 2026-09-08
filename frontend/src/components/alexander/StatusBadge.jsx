import { cn } from "@/lib/utils";

const TONES = {
  ACTIVE: "border-emerald-400/30 text-emerald-300",
  SUSPENDED: "border-amber-400/30 text-amber-300",
  DISABLED: "border-rose-400/30 text-rose-300",
  COMPLETED: "border-gold/40 text-gold-light",
  IN_PROGRESS: "border-sky-400/30 text-sky-300",
  NOT_STARTED: "border-white/10 text-slate-400",
  DEFAULT: "border-white/10 text-slate-300",
};

export const StatusBadge = ({ status, label, className, testId }) => (
  <span
    data-testid={testId}
    className={cn(
      "mono inline-flex items-center gap-2 rounded-full border px-3 py-1 text-[10px] uppercase tracking-[0.18em]",
      TONES[status] || TONES.DEFAULT,
      className
    )}
  >
    <span className="h-1.5 w-1.5 rounded-full bg-current" />
    {label || String(status || "").replace(/_/g, " ")}
  </span>
);
