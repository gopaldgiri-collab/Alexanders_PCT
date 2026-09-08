import { cn } from "@/lib/utils";

export const Panel = ({ className, children, testId, ...props }) => (
  <section
    data-testid={testId}
    className={cn("glass-panel rounded-lg p-6 sm:p-8", className)}
    {...props}
  >
    {children}
  </section>
);

export const PanelHeading = ({ eyebrow, title, description, action }) => (
  <div className="mb-6 flex flex-wrap items-start justify-between gap-4">
    <div>
      {eyebrow && <p className="eyebrow mb-2">{eyebrow}</p>}
      <h2 className="display text-xl font-semibold text-slate-100 sm:text-2xl">{title}</h2>
      {description && <p className="mt-2 max-w-xl text-sm text-slate-400">{description}</p>}
    </div>
    {action}
  </div>
);

export const FieldRow = ({ label, value, mono = false, testId }) => (
  <div className="flex flex-col gap-1 border-b border-white/5 py-3 sm:flex-row sm:items-center sm:justify-between">
    <dt className="text-xs uppercase tracking-[0.18em] text-slate-500">{label}</dt>
    <dd
      data-testid={testId}
      className={cn("text-sm text-slate-200", mono && "mono text-gold-light")}
    >
      {value}
    </dd>
  </div>
);
