import React, { useEffect, useRef, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { ArrowUpRight, ChevronDown } from "lucide-react";
import { cn } from "@/lib/utils";

export function NavDropdown({ label, items, testId, align = "left", variant = "link", active = false }) {
  const [open, setOpen] = useState(false);
  const ref = useRef(null);
  const timer = useRef(null);
  const openedAt = useRef(0);
  const location = useLocation();

  useEffect(() => { setOpen(false); }, [location.pathname]);

  useEffect(() => {
    if (!open) return undefined;
    const onDown = (e) => { if (ref.current && !ref.current.contains(e.target)) setOpen(false); };
    const onKey = (e) => { if (e.key === "Escape") setOpen(false); };
    document.addEventListener("mousedown", onDown);
    document.addEventListener("keydown", onKey);
    return () => { document.removeEventListener("mousedown", onDown); document.removeEventListener("keydown", onKey); };
  }, [open]);

  const show = () => {
    clearTimeout(timer.current);
    setOpen((v) => { if (!v) openedAt.current = Date.now(); return true; });
  };
  const toggle = () => {
    if (Date.now() - openedAt.current < 400) return setOpen(true);
    setOpen((v) => !v);
  };
  const hide = () => { timer.current = setTimeout(() => setOpen(false), 140); };

  return (
    <div ref={ref} className="relative" onMouseEnter={show} onMouseLeave={hide}>
      <button type="button" aria-haspopup="menu" aria-expanded={open} data-testid={`${testId}-trigger`}
        onClick={toggle}
        className={cn(
          "mono inline-flex items-center gap-1.5 whitespace-nowrap text-[11px] font-semibold uppercase tracking-[0.14em] transition-colors duration-200",
          variant === "cta"
            ? "rounded-full bg-gold px-5 py-2.5 text-obsidian shadow-[0_14px_30px_-18px_rgba(111,82,16,0.8)] hover:bg-gold-muted active:scale-95"
            : cn("py-2", open || active ? "text-gold-deep" : "text-slate-500 hover:text-slate-100"),
        )}>
        {label}
        <ChevronDown className={cn("h-3.5 w-3.5 transition-transform duration-300", open && "rotate-180")} />
      </button>
      {open && <MenuCard items={items} align={align} testId={testId} />}
    </div>
  );
}

const MenuCard = ({ items, align, testId }) => (
  <div className={cn("absolute top-full z-50 pt-3", align === "right" ? "right-0" : "-left-6")}>
    <div role="menu" data-testid={`${testId}-menu`}
      className="relative w-80 origin-top overflow-hidden rounded-2xl border border-gold/25 bg-[rgba(250,247,241,0.9)] p-2 shadow-[0_30px_70px_-28px_rgba(26,21,9,0.45)] backdrop-blur-xl duration-200 animate-in fade-in zoom-in-95 slide-in-from-top-2">
      <span aria-hidden="true" className="pointer-events-none absolute inset-x-6 top-0 h-px bg-gradient-to-r from-transparent via-gold to-transparent" />
      <span aria-hidden="true" className="pointer-events-none absolute -right-10 -top-12 h-28 w-28 rounded-full bg-gold/20 blur-2xl" />
      {items.map((item, i) => <MenuItem key={item.path} item={item} index={i} testId={testId} />)}
    </div>
  </div>
);

const MenuItem = ({ item, index, testId }) => {
  const Icon = item.icon;
  return (
    <Link to={item.path} role="menuitem" data-testid={`${testId}-item-${item.label.toLowerCase().replace(/\s+/g, "-")}`}
      style={{ animationDelay: `${index * 45}ms`, animationFillMode: "both" }}
      className="group relative flex items-center gap-3 rounded-xl px-3 py-3 transition-colors duration-200 animate-in fade-in slide-in-from-left-2 hover:bg-gold/[0.09]">
      {Icon && (
        <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-gold/30 bg-surface text-gold-deep transition-transform duration-300 group-hover:-rotate-6 group-hover:scale-110">
          <Icon className="h-4 w-4" />
        </span>
      )}
      <span className="min-w-0 flex-1">
        <span className="display block whitespace-nowrap text-sm text-slate-100">{item.label}</span>
        {item.blurb && <span className="block truncate text-[11px] text-slate-500">{item.blurb}</span>}
      </span>
      <ArrowUpRight className="h-4 w-4 -translate-x-1 text-gold-deep opacity-0 transition duration-200 group-hover:translate-x-0 group-hover:opacity-100" />
    </Link>
  );
};
