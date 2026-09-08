import { Link } from "react-router-dom";
import { ChevronRight } from "lucide-react";

export const Breadcrumbs = ({ trail = [] }) => (
  <nav aria-label="World location" data-testid="world-breadcrumbs" className="flex flex-wrap items-center gap-2">
    {trail.map((node, index) => (
      <span key={`${node.label}-${index}`} className="flex items-center gap-2">
        {index > 0 && <ChevronRight className="h-3 w-3 text-slate-600" aria-hidden="true" />}
        {node.to ? (
          <Link to={node.to} className="mono text-[10px] uppercase tracking-[0.18em] text-slate-500 hover:text-gold-light">
            {node.label}
          </Link>
        ) : (
          <span className="mono text-[10px] uppercase tracking-[0.18em] text-gold-light">{node.label}</span>
        )}
      </span>
    ))}
  </nav>
);

export const WorldCard = ({ to, title, subtitle, image, meta, testId }) => (
  <Link to={to} data-testid={testId}
    className="group block overflow-hidden rounded-lg border border-white/[0.07] bg-[rgba(18,18,26,0.6)] transition-all duration-300 hover:-translate-y-1 hover:border-gold/30">
    <div className="relative h-32 overflow-hidden bg-surface">
      {image ? (
        <img src={image} alt={title} className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-105" />
      ) : (
        <div className="grid h-full place-items-center">
          <span className="display text-xl text-gold/30">{title?.slice(0, 2).toUpperCase()}</span>
        </div>
      )}
    </div>
    <div className="p-5">
      <h3 className="display text-base text-slate-100">{title}</h3>
      {subtitle && <p className="mt-1 text-xs text-slate-500">{subtitle}</p>}
      {meta && <p className="mono mt-4 text-[10px] uppercase tracking-[0.16em] text-slate-600">{meta}</p>}
    </div>
  </Link>
);
