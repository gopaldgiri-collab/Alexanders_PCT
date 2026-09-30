import React from "react";
import { NavLink, useLocation } from "react-router-dom";
import { NAV_ACCENT, SIDEBAR_SECTIONS } from "@/constants/navigation";
import { cn } from "@/lib/utils";

/**
 * Persistent left navigation — people first, digital life underneath.
 * Desktop only — the header menu still serves tablet and mobile.
 */
export const SideNav = ({ counts = {} }) => {
  const { pathname, search } = useLocation();
  const current = `${pathname}${search}`;

  return (
    <aside data-testid="side-nav"
      className="sticky top-[73px] hidden h-[calc(100vh-73px)] w-60 shrink-0 overflow-y-auto py-10 pr-2 xl:block">
      <nav aria-label="Alexander sections" className="space-y-7">
        {SIDEBAR_SECTIONS.map((section) => (
          <div key={section.id}>
            <p className="eyebrow mb-3 px-3">{section.label}</p>
            <ul className="space-y-0.5">
              {section.items.map((item) => {
                const active = current === item.path ||
                  (item.path.indexOf("?") === -1 && pathname === item.path);
                const count = counts[item.id] || 0;
                return (
                  <li key={`${section.id}-${item.id}`}>
                    <NavLink to={item.path} data-testid={`side-nav-${section.id}-${item.id}`}
                      className={cn(
                        "group flex items-center justify-between rounded-lg px-3 py-2 text-sm transition-all duration-200",
                        active
                          ? cn("font-medium", NAV_ACCENT[item.id]
                            ? cn(NAV_ACCENT[item.id].active, NAV_ACCENT[item.id].bar)
                            : "bg-gold/[0.14] text-gold-light shadow-[inset_2px_0_0_0_#c8a24a]")
                          : cn("text-slate-400 hover:bg-white/[0.04]", NAV_ACCENT[item.id]?.hover || "hover:text-slate-200")
                      )}>
                      <span className="truncate">{item.label}</span>
                      {count > 0 && (
                        <span data-testid={`side-nav-badge-${item.id}`}
                          className="mono grid h-5 min-w-5 place-items-center rounded-full bg-gold px-1.5 text-[10px] font-semibold text-obsidian">
                          {count > 9 ? "9+" : count}
                        </span>
                      )}
                    </NavLink>
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </nav>
      <div className="gold-rule my-7" />
      <p className="px-3 text-[10px] leading-relaxed text-slate-600">
        Alexanders.life is an 18+ community. Be kind, stay safe, report anything that feels wrong.
      </p>
    </aside>
  );
};
