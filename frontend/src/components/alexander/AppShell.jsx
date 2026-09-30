import { useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import {
  Compass, Heart, Home, LogOut, Menu, MessageCircle, Settings as SettingsIcon, ShieldCheck, Sparkles,
  UserRound, Users, X,
} from "lucide-react";
import { Logo } from "@/components/alexander/Logo";
import { AvatarOrb } from "@/components/alexander/AvatarOrb";
import { NotificationBell } from "@/components/alexander/NotificationBell";
import { SideNav } from "@/components/alexander/SideNav";
import { NAV_ACCENT, PRIMARY_NAV, SECONDARY_NAV } from "@/constants/navigation";
import { useAuth } from "@/context/AuthContext";
import { useSocial } from "@/context/SocialContext";
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { cn } from "@/lib/utils";

const linkClass = (id) => ({ isActive }) =>
  cn(
    "relative rounded-full px-3 py-1.5 text-[13px] font-medium transition-colors",
    isActive ? NAV_ACCENT[id]?.active || "bg-gold/[0.14] text-gold-deep"
      : cn("text-slate-400", NAV_ACCENT[id]?.hover || "hover:text-slate-100")
  );

const MOBILE_TABS = [
  { id: "home", label: "Home", path: "/dashboard", icon: Home },
  { id: "discover", label: "Discover", path: "/discover", icon: Compass },
  { id: "connections", label: "People", path: "/connections", icon: Users },
  { id: "messages", label: "Chats", path: "/messages", icon: MessageCircle },
  { id: "experiences", label: "Experiences", path: "/experiences", icon: Sparkles },
];

const Badge = ({ count, className }) =>
  count > 0 ? (
    <span className={cn("mono grid h-4 min-w-4 place-items-center rounded-full bg-gold px-1 text-[9px] font-semibold text-obsidian", className)}>
      {count > 9 ? "9+" : count}
    </span>
  ) : null;

export const AppShell = ({ children }) => {
  const { session, logout } = useAuth();
  const { overview } = useSocial();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const identity = session?.identity;
  const navCounts = {
    messages: overview?.unread_messages || 0,
    connections: overview?.pending_connection_requests || 0,
  };

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  return (
    <div className="min-h-screen pb-20 lg:pb-0">
      <header className="sticky top-0 z-40 border-b border-[#1a1509]/[0.08] bg-[rgba(250,247,241,0.9)] backdrop-blur-xl">
        <div className="mx-auto flex w-full max-w-[1680px] items-center gap-6 px-4 py-3.5 sm:px-6 lg:px-10">
          <Logo to="/dashboard" />

          <nav aria-label="Primary" className="hidden flex-1 items-center gap-1 lg:flex xl:hidden">
            {PRIMARY_NAV.map((m) => (
              <NavLink key={m.id} to={m.path} className={linkClass(m.id)} data-testid={`nav-link-${m.id}`}>
                <span className="relative">
                  {m.label}
                  <Badge count={navCounts[m.id]} className="absolute -right-3.5 -top-2" />
                </span>
              </NavLink>
            ))}
          </nav>

          <div className="ml-auto flex items-center gap-3">
            <Link to="/discover" data-testid="header-discover-cta"
              className="hidden items-center gap-2 rounded-full border border-gold/30 bg-gold/[0.08] px-3.5 py-1.5 text-xs font-medium text-gold-deep transition-colors hover:bg-gold/[0.16] sm:inline-flex">
              <Heart className="h-3.5 w-3.5" /> Meet people
            </Link>

            <NotificationBell />

            <DropdownMenu>
              <DropdownMenuTrigger data-testid="header-profile-trigger" aria-label="Account menu" className="rounded-full">
                <AvatarOrb src={session?.avatar?.image_url} size="sm" testId="header-avatar" />
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-60 border-[#1a1509]/10 bg-[#ffffff] shadow-xl">
                <div className="px-2 py-2">
                  <p className="text-sm font-semibold text-slate-100">{identity?.alexander_id || "Alexander"}</p>
                  <p className="mt-0.5 text-[11px] text-slate-500">This is you on Alexanders.life</p>
                </div>
                <DropdownMenuSeparator className="bg-white/10" />
                <DropdownMenuItem asChild data-testid="menu-profile-link">
                  <Link to="/profile" className="flex items-center gap-2 text-slate-300">
                    <UserRound className="h-4 w-4" /> Edit my profile
                  </Link>
                </DropdownMenuItem>
                <DropdownMenuItem asChild data-testid="menu-public-profile-link">
                  <Link to={identity?.alexander_id ? `/person/${identity.alexander_id}` : "/discover"} className="flex items-center gap-2 text-slate-300">
                    <Users className="h-4 w-4" /> View my profile
                  </Link>
                </DropdownMenuItem>
                <DropdownMenuSeparator className="bg-white/10" />
                <p className="eyebrow px-2 pb-1 pt-2">My Life</p>
                {SECONDARY_NAV.filter((s) => s.id !== "settings").map((s) => (
                  <DropdownMenuItem asChild key={s.id} data-testid={`menu-secondary-${s.id}`}>
                    <Link to={s.path} className="text-slate-300">{s.label}</Link>
                  </DropdownMenuItem>
                ))}
                <DropdownMenuSeparator className="bg-white/10" />
                {session?.account?.role === "ADMIN" && (
                  <DropdownMenuItem asChild data-testid="menu-admin-safety-link">
                    <Link to="/admin/safety" className="flex items-center gap-2 text-slate-300">
                      <ShieldCheck className="h-4 w-4" /> Safety dashboard
                    </Link>
                  </DropdownMenuItem>
                )}
                {session?.account?.role === "ADMIN" && (
                  <DropdownMenuItem asChild data-testid="menu-admin-invites-link">
                    <Link to="/admin/invites" className="flex items-center gap-2 text-slate-300">
                      <ShieldCheck className="h-4 w-4" /> Invite insights
                    </Link>
                  </DropdownMenuItem>
                )}
                <DropdownMenuItem asChild data-testid="menu-settings-link">
                  <Link to="/settings" className="flex items-center gap-2 text-slate-300">
                    <SettingsIcon className="h-4 w-4" /> Settings
                  </Link>
                </DropdownMenuItem>
                <DropdownMenuItem data-testid="menu-logout-button" onClick={handleLogout} className="flex items-center gap-2 text-rose-700">
                  <LogOut className="h-4 w-4" /> Log out
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>

            <button data-testid="mobile-nav-toggle" aria-label="Toggle navigation" aria-expanded={open}
              onClick={() => setOpen((v) => !v)} className="text-slate-300 lg:hidden">
              {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>
        </div>

        {open && (
          <nav data-testid="mobile-nav" aria-label="Mobile navigation" className="max-h-[75vh] overflow-y-auto border-t border-[#1a1509]/[0.06] bg-[#faf7f1] px-4 py-4 lg:hidden">
            <p className="eyebrow mb-2">People</p>
            <ul className="mb-4 space-y-0.5">
              {PRIMARY_NAV.map((m) => (
                <li key={m.id}>
                  <NavLink to={m.path} data-testid={`mobile-nav-link-${m.id}`} onClick={() => setOpen(false)}
                    className={({ isActive }) => cn("flex items-center justify-between rounded-lg px-2 py-2.5 text-[15px]", isActive ? cn("font-medium", NAV_ACCENT[m.id]?.active || "bg-gold/[0.12] text-gold-deep") : "text-slate-200")}>
                    {m.label}
                    <Badge count={navCounts[m.id]} />
                  </NavLink>
                </li>
              ))}
            </ul>
            <p className="eyebrow mb-2">My Life</p>
            <ul className="space-y-0.5">
              {[...SECONDARY_NAV, { id: "notifications", label: "Notifications", path: "/notifications" }].map((m) => (
                <li key={m.id}>
                  <NavLink to={m.path} data-testid={`mobile-nav-link-${m.id}`} onClick={() => setOpen(false)}
                    className="block rounded-lg px-2 py-2 text-sm text-slate-400">
                    {m.label}
                  </NavLink>
                </li>
              ))}
            </ul>
          </nav>
        )}
      </header>

      <div className="mx-auto flex w-full max-w-[1680px] gap-8 px-4 sm:px-6 lg:px-10">
        <SideNav counts={navCounts} />
        <main className="min-w-0 flex-1 py-6 sm:py-10">{children}</main>
      </div>

      <footer className="mx-auto hidden w-full max-w-[1680px] px-4 pb-10 sm:px-6 lg:block lg:px-10">
        <div className="gold-rule mb-4" />
        <p className="text-[11px] uppercase tracking-[0.22em] text-slate-600">
          Alexanders.life · Meet. Connect. Date. Live.
        </p>
      </footer>

      {/* Mobile-first bottom tabs: the social actions are always one tap away. */}
      <nav aria-label="Quick navigation" data-testid="mobile-tab-bar"
        className="fixed inset-x-0 bottom-0 z-40 border-t border-[#1a1509]/[0.08] bg-[rgba(255,255,255,0.96)] backdrop-blur-xl lg:hidden">
        <ul className="mx-auto grid max-w-lg grid-cols-5">
          {MOBILE_TABS.map(({ id, label, path, icon: Icon }) => (
            <li key={id}>
              <NavLink to={path} data-testid={`mobile-tab-${id}`}
                className={({ isActive }) => cn("relative flex flex-col items-center gap-1 py-2.5 text-[10px] font-medium", isActive ? NAV_ACCENT[id]?.tab || "text-gold-deep" : "text-slate-500")}>
                <Icon className="h-5 w-5" />
                {label}
                <Badge count={navCounts[id]} className="absolute right-[26%] top-1.5" />
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
    </div>
  );
};
