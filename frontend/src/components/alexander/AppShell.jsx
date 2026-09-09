import { useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import { Menu, X, LogOut, Settings as SettingsIcon, UserRound, Users } from "lucide-react";
import { Logo } from "@/components/alexander/Logo";
import { AvatarOrb } from "@/components/alexander/AvatarOrb";
import { AlexBalance } from "@/components/alexander/AlexBalance";
import { NotificationBell } from "@/components/alexander/NotificationBell";
import { SideNav } from "@/components/alexander/SideNav";
import { NAV_MODULES } from "@/constants/navigation";
import { useAuth } from "@/context/AuthContext";
import { useSocial } from "@/context/SocialContext";
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { cn } from "@/lib/utils";

const linkClass = ({ isActive }) =>
  cn(
    "relative px-1 py-2 text-xs uppercase tracking-[0.18em] transition-colors",
    isActive ? "text-gold-light" : "text-slate-400 hover:text-slate-100"
  );

export const AppShell = ({ children }) => {
  const { session, logout } = useAuth();
  const { overview } = useSocial();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const identity = session?.identity;
  const wallet = session?.wallet;
  const navCounts = {
    messages: overview?.unread_messages || 0,
    citizens: overview?.pending_connection_requests || 0,
  };

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-40 border-b border-[#1a1509]/[0.08] bg-[rgba(250,247,241,0.9)] backdrop-blur-xl">
        <div className="mx-auto flex w-full max-w-[1680px] items-center gap-6 px-4 py-4 sm:px-6 lg:px-10">
          <Logo to="/dashboard" />

          <nav aria-label="Alexander modules" className="hidden flex-1 items-center gap-6 lg:flex xl:hidden">
            {NAV_MODULES.filter((m) => m.enabled).slice(0, 6).map((m) => (
              <NavLink key={m.id} to={m.path} className={linkClass} data-testid={`nav-link-${m.id}`}>
                <span className="relative">
                  {m.label}
                  {navCounts[m.id] > 0 && (
                    <span data-testid={`nav-badge-${m.id}`}
                      className="mono absolute -right-3.5 -top-2 grid h-4 min-w-4 place-items-center rounded-full bg-gold px-1 text-[9px] font-semibold text-obsidian">
                      {navCounts[m.id] > 9 ? "9+" : navCounts[m.id]}
                    </span>
                  )}
                </span>
              </NavLink>
            ))}
            {NAV_MODULES.filter((m) => !m.enabled).slice(0, 3).map((m) => (
              <span
                key={m.id}
                data-testid={`nav-locked-${m.id}`}
                title="Coming soon"
                aria-disabled="true"
                className="cursor-not-allowed px-1 py-2 text-xs uppercase tracking-[0.18em] text-slate-600"
              >
                {m.label}
              </span>
            ))}
          </nav>

          <div className="ml-auto flex items-center gap-4">
            {identity && (
              <span
                data-testid="header-alexander-id"
                className="mono hidden rounded-full border border-gold/25 px-3 py-1 text-[11px] text-gold-light sm:inline-block"
              >
                {identity.alexander_id}
              </span>
            )}
            {wallet && <AlexBalance balance={wallet.total ?? wallet.balance} size="sm" testId="header-alex-balance" className="hidden sm:flex" />}

            <NotificationBell />

            <DropdownMenu>
              <DropdownMenuTrigger data-testid="header-profile-trigger" aria-label="Account menu" className="rounded-full">
                <AvatarOrb src={session?.avatar?.image_url} size="sm" testId="header-avatar" />
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-56 border-white/10 bg-[rgba(15,15,20,0.97)] backdrop-blur-xl">
                <div className="px-2 py-2">
                  <p className="mono text-xs text-gold-light">{identity?.alexander_id || "Citizen"}</p>
                  <p className="mt-1 text-[11px] text-slate-500">Alexander citizen</p>
                </div>
                <DropdownMenuSeparator className="bg-white/10" />
                <DropdownMenuItem asChild data-testid="menu-profile-link">
                  <Link to="/profile" className="flex items-center gap-2 text-slate-300">
                    <UserRound className="h-4 w-4" /> Profile
                  </Link>
                </DropdownMenuItem>
                <DropdownMenuItem asChild data-testid="menu-public-profile-link">
                  <Link to={identity?.alexander_id ? `/citizen/${identity.alexander_id}` : "/citizens"} className="flex items-center gap-2 text-slate-300">
                    <Users className="h-4 w-4" /> Public profile
                  </Link>
                </DropdownMenuItem>
                <DropdownMenuItem asChild data-testid="menu-settings-link">
                  <Link to="/settings" className="flex items-center gap-2 text-slate-300">
                    <SettingsIcon className="h-4 w-4" /> Settings
                  </Link>
                </DropdownMenuItem>
                <DropdownMenuSeparator className="bg-white/10" />
                <DropdownMenuItem data-testid="menu-logout-button" onClick={handleLogout} className="flex items-center gap-2 text-rose-300">
                  <LogOut className="h-4 w-4" /> Log out
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>

            <button
              data-testid="mobile-nav-toggle"
              aria-label="Toggle navigation"
              aria-expanded={open}
              onClick={() => setOpen((v) => !v)}
              className="text-slate-300 lg:hidden"
            >
              {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>
        </div>

        {open && (
          <nav data-testid="mobile-nav" aria-label="Mobile navigation" className="border-t border-white/[0.06] bg-[rgba(10,10,15,0.97)] px-4 py-4 lg:hidden">
            <ul className="space-y-1">
              {NAV_MODULES.map((m) => (
                <li key={m.id}>
                  {m.enabled ? (
                    <NavLink
                      to={m.path}
                      data-testid={`mobile-nav-link-${m.id}`}
                      onClick={() => setOpen(false)}
                      className={({ isActive }) =>
                        cn("flex items-center justify-between py-2 text-sm uppercase tracking-[0.16em]", isActive ? "text-gold-light" : "text-slate-300")
                      }
                    >
                      {m.label}
                      {navCounts[m.id] > 0 && (
                        <span className="mono grid h-4 min-w-4 place-items-center rounded-full bg-gold px-1 text-[9px] font-semibold text-obsidian">
                          {navCounts[m.id] > 9 ? "9+" : navCounts[m.id]}
                        </span>
                      )}
                    </NavLink>
                  ) : (
                    <span className="flex items-center justify-between py-2 text-sm uppercase tracking-[0.16em] text-slate-600">
                      {m.label}
                      <span className="mono text-[10px] tracking-[0.2em] text-slate-600">Soon</span>
                    </span>
                  )}
                </li>
              ))}
              <li>
                <NavLink to="/notifications" onClick={() => setOpen(false)} data-testid="mobile-nav-link-notifications" className="block py-2 text-sm uppercase tracking-[0.16em] text-slate-300">
                  Notifications
                </NavLink>
              </li>
              <li>
                <NavLink to="/settings" onClick={() => setOpen(false)} data-testid="mobile-nav-link-settings" className="block py-2 text-sm uppercase tracking-[0.16em] text-slate-300">
                  Settings
                </NavLink>
              </li>
            </ul>
          </nav>
        )}
      </header>

      <div className="mx-auto flex w-full max-w-[1680px] gap-8 px-4 sm:px-6 lg:px-10">
        <SideNav counts={navCounts} />
        <main className="min-w-0 flex-1 py-10">{children}</main>
      </div>

      <footer className="mx-auto w-full max-w-[1680px] px-4 pb-10 sm:px-6 lg:px-10">
        <div className="gold-rule mb-4" />
        <p className="text-[11px] uppercase tracking-[0.22em] text-slate-600">
          Alexander · Digital Life
        </p>
      </footer>
    </div>
  );
};
