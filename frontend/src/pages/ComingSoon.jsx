import { Link, useLocation } from "react-router-dom";
import { Lock } from "lucide-react";
import { Button } from "@/components/ui/button";
import { NAV_MODULES } from "@/constants/navigation";

export default function ComingSoon() {
  const { pathname } = useLocation();
  const module = NAV_MODULES.find((m) => m.path === pathname);

  return (
    <div data-testid="coming-soon-page" className="mx-auto max-w-2xl py-16">
      <p className="eyebrow mb-4">{module?.badge || "Later phase"}</p>
      <h1 className="display text-3xl text-slate-100 sm:text-4xl">{module?.label || "This module"}</h1>
      <p className="mt-4 text-sm leading-relaxed text-slate-400">
        {module?.description || "This part of Alexander is not open yet."}
      </p>
      <div className="mt-8 flex items-center gap-2 text-[11px] uppercase tracking-[0.22em] text-slate-500">
        <Lock className="h-3 w-3" aria-hidden="true" /> Coming Soon
      </div>
      <Button asChild variant="outline" data-testid="coming-soon-home-button"
        className="mt-10 h-11 rounded-full border-white/15 bg-transparent text-slate-200 hover:border-gold/40 hover:text-gold-light">
        <Link to="/dashboard">Back to Home</Link>
      </Button>
    </div>
  );
}
