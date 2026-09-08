import { Link } from "react-router-dom";

export const Logo = ({ to = "/", compact = false, testId = "alexander-logo" }) => (
  <Link to={to} data-testid={testId} className="group flex items-center gap-3" aria-label="Alexander home">
    <span className="relative grid h-9 w-9 place-items-center border border-gold/40 bg-gradient-to-br from-gold/20 to-transparent">
      <span className="display text-sm font-bold text-gold-light">A</span>
      <span className="absolute inset-0 border border-white/5" />
    </span>
    {!compact && (
      <span className="display text-base font-semibold tracking-[0.35em] text-slate-100 transition-colors group-hover:text-gold-light">
        ALEXANDER
      </span>
    )}
  </Link>
);
