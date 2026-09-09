import { cn } from "@/lib/utils";

const TONES = {
  ONLINE: "bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.8)]",
  RECENTLY_ACTIVE: "bg-amber-300/80",
  OFFLINE: "bg-slate-600",
};

const LABELS = {
  ONLINE: "Online",
  RECENTLY_ACTIVE: "Recently active",
  OFFLINE: "Offline",
};

/** Digital presence only — Alexander never tracks physical-world location. */
export const PresenceDot = ({ status, label, className, testId }) => {
  if (!status) return null;
  return (
    <span data-testid={testId}
      className={cn("mono inline-flex items-center gap-2 text-[10px] uppercase tracking-[0.16em] text-slate-500", className)}>
      <span className={cn("h-1.5 w-1.5 rounded-full", TONES[status] || TONES.OFFLINE)} aria-hidden="true" />
      {label || LABELS[status] || ""}
    </span>
  );
};
