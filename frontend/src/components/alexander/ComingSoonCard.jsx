import { Lock } from "lucide-react";

export const ComingSoonCard = ({ module }) => (
  <article
    data-testid={`coming-soon-card-${module.id}`}
    aria-disabled="true"
    className="group relative overflow-hidden rounded-lg border border-white/[0.07] bg-[rgba(18,18,26,0.6)] p-6 transition-all duration-300 hover:-translate-y-1 hover:border-gold/30"
  >
    <div className="mb-6 flex items-start justify-between gap-3">
      <h3 className="display text-lg text-slate-200">{module.label}</h3>
      <span className="mono text-[10px] uppercase tracking-[0.2em] text-gold/70">{module.badge}</span>
    </div>
    <p className="min-h-[40px] text-sm leading-relaxed text-slate-500">{module.description}</p>
    <div className="mt-6 flex items-center gap-2 text-[11px] uppercase tracking-[0.2em] text-slate-500">
      <Lock className="h-3 w-3" aria-hidden="true" />
      Coming Soon
    </div>
  </article>
);
