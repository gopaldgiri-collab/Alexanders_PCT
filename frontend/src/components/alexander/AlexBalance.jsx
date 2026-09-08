import { formatAlex } from "@/lib/format";
import { cn } from "@/lib/utils";

export const AlexBalance = ({ balance, currency = "ALEX", size = "md", className, testId = "alex-balance-display" }) => {
  const sizes = {
    sm: "text-sm",
    md: "text-2xl sm:text-3xl",
    lg: "text-4xl sm:text-5xl",
  };
  return (
    <div className={cn("flex items-baseline gap-2", className)} data-testid={testId}>
      <span className={cn("mono font-semibold tracking-tight gold-text", sizes[size])}>
        {formatAlex(balance)}
      </span>
      <span className="mono text-[11px] uppercase tracking-[0.24em] text-gold/70">{currency}</span>
    </div>
  );
};
