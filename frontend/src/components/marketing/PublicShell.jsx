/**
 * Public marketing shell: premium navigation, mobile drawer and footer.
 *
 * The shell is used only by the public website. Authenticated game screens keep
 * using the existing AppShell, and the calls to action here route into the
 * existing /register, /login and /dashboard routes — no second auth system.
 */
import React, { useEffect, useState } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";
import { Compass, Globe2, LogIn, Menu, Sparkles, UserPlus, X } from "lucide-react";
import { FOOTER_SECTIONS, PUBLIC_NAV } from "@/constants/marketing";
import { useEntryRoutes } from "@/components/marketing/MarketingUI";
import { NavDropdown } from "@/components/marketing/NavDropdown";
import { useSeo } from "@/lib/seo";
import { cn } from "@/lib/utils";

const Wordmark = ({ className }) => (
  <Link to="/" className={cn("group flex items-center gap-2.5", className)} data-testid="public-wordmark">
    <span aria-hidden="true"
      className="mono flex h-8 w-8 items-center justify-center rounded-lg border border-gold/40 bg-gold/[0.08] text-[13px] font-semibold text-gold-deep">
      A
    </span>
    <span className="display text-sm font-semibold uppercase tracking-[0.2em] text-slate-100">
      Alexanders<span className="text-gold-deep">.life</span>
    </span>
  </Link>
);

const EXPLORE_ICONS = { "/world": Globe2, "/life": Sparkles, "/how-it-works": Compass };
const PRIMARY_NAV = PUBLIC_NAV.filter((i) => !i.explore);
const EXPLORE_NAV = PUBLIC_NAV.filter((i) => i.explore).map((i) => ({ ...i, icon: EXPLORE_ICONS[i.path] }));
const AUTH_ITEMS = [
  { label: "Sign up", path: "/register", icon: UserPlus, blurb: "Create your free profile" },
  { label: "Sign in", path: "/login", icon: LogIn, blurb: "Welcome back to your people" },
];

const MobileLink = ({ item, small }) => (
  <NavLink to={item.path}
    className={({ isActive }) => cn(
      "display rounded-xl px-3 transition-colors",
      small ? "py-2 text-lg" : "py-3 text-xl",
      isActive ? "text-gold-deep" : "text-slate-100 hover:text-gold-deep",
    )}>
    {item.label}
  </NavLink>
);

export function PublicShell({ children, seo }) {
  const location = useLocation();
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const { authenticated, enterPath, enterLabel } = useEntryRoutes();

  useSeo(seo);

  useEffect(() => {
    setOpen(false);
    window.scrollTo({ top: 0, behavior: "auto" });
  }, [location.pathname]);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 12);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    document.body.style.overflow = open ? "hidden" : "";
    return () => { document.body.style.overflow = ""; };
  }, [open]);

  return (
    <div className="min-h-screen overflow-x-hidden bg-canvas">
      <header
        className={cn(
          "sticky top-0 z-50 transition-all duration-300",
          scrolled
            ? "border-b border-gold/20 bg-[rgba(250,247,241,0.92)] backdrop-blur-md"
            : "border-b border-transparent",
        )}>
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-6 px-4 py-4 sm:px-6 lg:px-12">
          <Wordmark />

          <nav aria-label="Primary" className="hidden items-center gap-7 lg:flex">
            {PRIMARY_NAV.map((item) => (
              <NavLink key={item.path} to={item.path}
                className={({ isActive }) => cn(
                  "mono whitespace-nowrap text-[11px] font-semibold uppercase tracking-[0.14em] transition-colors",
                  isActive ? "text-gold-deep" : "text-slate-500 hover:text-slate-100",
                )}>
                {item.label}
              </NavLink>
            ))}
            <NavDropdown label="Explore" items={EXPLORE_NAV} testId="nav-explore"
              active={EXPLORE_NAV.some((i) => i.path === location.pathname)} />
          </nav>

          <div className="hidden items-center lg:flex">
            {authenticated ? (
              <Link to={enterPath} data-testid="nav-open-app"
                className="mono whitespace-nowrap rounded-full bg-gold px-5 py-2.5 text-[11px] font-semibold uppercase tracking-[0.14em] text-obsidian transition-colors hover:bg-gold-muted active:scale-95">
                {enterLabel}
              </Link>
            ) : (
              <NavDropdown label="Join Alexanders" items={AUTH_ITEMS} testId="nav-join" align="right" variant="cta" />
            )}
          </div>

          <button type="button" onClick={() => setOpen(true)} aria-label="Open menu"
            data-testid="public-nav-toggle"
            className="inline-flex h-10 w-10 items-center justify-center rounded-lg border border-gold/25 text-gold-deep lg:hidden">
            <Menu className="h-5 w-5" />
          </button>
        </div>
      </header>

      {open && (
        <div className="fixed inset-0 z-[60] lg:hidden" role="dialog" aria-modal="true"
          data-testid="public-nav-drawer">
          <button type="button" aria-label="Close menu" onClick={() => setOpen(false)}
            className="absolute inset-0 bg-[rgba(26,21,9,0.45)] backdrop-blur-sm" />
          <div className="absolute inset-y-0 right-0 flex w-full max-w-sm flex-col bg-canvas px-6 py-5 shadow-[-24px_0_60px_-30px_rgba(26,21,9,0.4)]">
            <div className="flex items-center justify-between">
              <Wordmark />
              <button type="button" onClick={() => setOpen(false)} aria-label="Close menu"
                className="inline-flex h-10 w-10 items-center justify-center rounded-lg border border-gold/25 text-gold-deep">
                <X className="h-5 w-5" />
              </button>
            </div>
            <nav aria-label="Mobile" className="mt-8 flex flex-1 flex-col gap-1 overflow-y-auto">
              {PRIMARY_NAV.map((item) => <MobileLink key={item.path} item={item} />)}
              <p className="eyebrow mt-6 px-3">Explore</p>
              {EXPLORE_NAV.map((item) => <MobileLink key={item.path} item={item} small />)}
            </nav>
            <div className="mt-6 space-y-3 border-t border-gold/20 pt-6">
              {authenticated ? (
                <Link to={enterPath} data-testid="mobile-open-app"
                  className="mono block rounded-full bg-gold px-5 py-3.5 text-center text-[11px] font-semibold uppercase tracking-[0.16em] text-obsidian">
                  {enterLabel}
                </Link>
              ) : (
                <>
                  <p className="eyebrow text-center">Join Alexanders</p>
                  <Link to="/register" data-testid="mobile-sign-up"
                    className="mono block rounded-full bg-gold px-5 py-3.5 text-center text-[11px] font-semibold uppercase tracking-[0.16em] text-obsidian">
                    Sign up
                  </Link>
                  <Link to="/login" data-testid="mobile-sign-in"
                    className="mono block rounded-full border border-gold/35 px-5 py-3.5 text-center text-[11px] font-semibold uppercase tracking-[0.16em] text-gold-deep">
                    Sign in
                  </Link>
                </>
              )}
            </div>
          </div>
        </div>
      )}

      <main>{children}</main>

      <footer className="border-t border-gold/20 bg-surface">
        <div className="mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:px-12">
          <div className="grid grid-cols-2 gap-10 lg:grid-cols-[1.4fr_repeat(5,1fr)]">
            <div className="col-span-2 lg:col-span-1">
              <Wordmark />
              <p className="display mt-5 max-w-xs text-lg text-slate-100">Meet your people. Find your world.</p>
              <p className="mt-4 max-w-xs text-[11px] leading-relaxed text-slate-500">
                A social discovery platform to meet people, make friends, date and share experiences —
                with a digital world where your social life continues beyond the profile.
              </p>
            </div>
            {FOOTER_SECTIONS.map((section) => (
              <div key={section.title}>
                <p className="eyebrow">{section.title}</p>
                <ul className="mt-4 space-y-2.5">
                  {section.links.map((link) => (
                    <li key={link.path}>
                      <Link to={link.path}
                        className="text-sm text-slate-400 transition-colors hover:text-gold-deep">
                        {link.label}
                      </Link>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>

          <div className="gold-rule my-10" />

          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <p className="mono text-[10px] uppercase tracking-[0.2em] text-slate-500">
              alexanders.life · meet. connect. date. live.
            </p>
            <p className="max-w-2xl text-[11px] leading-relaxed text-slate-500">
              ALEX is a digital in-world currency used inside Alexanders.life. It does not represent
              real-world currency, securities or ownership of real-world assets.
            </p>
          </div>
        </div>
      </footer>
    </div>
  );
}
