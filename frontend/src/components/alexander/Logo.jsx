import { Link } from "react-router-dom";

export const Logo = ({ to = "/", compact = false, testId = "alexander-logo" }) => (
  <Link to={to} data-testid={testId} className="group flex items-center gap-3" aria-label="Alexanders.life home">
    <span className="relative grid h-9 w-9 place-items-center rounded-xl border border-gold/40 bg-gradient-to-br from-gold/20 to-transparent">
      <span className="display text-sm font-bold text-gold-light">A</span>
    </span>
    {!compact && (
      <span className="display text-[15px] font-semibold tracking-[0.18em] text-slate-100 transition-colors group-hover:text-gold-light">
        ALEXANDERS<span className="text-gold-deep">.life</span>
      </span>
    )}
  </Link>
);
