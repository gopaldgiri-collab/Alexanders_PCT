import React, { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Bell } from "lucide-react";
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { AvatarOrb } from "@/components/alexander/AvatarOrb";
import { api } from "@/lib/api";
import { useSocial } from "@/context/SocialContext";
import { formatRelative } from "@/lib/format";
import { cn } from "@/lib/utils";

export const notificationRoute = (item) => {
  switch (item.notification_type) {
    case "NEW_MESSAGE":
      return `/messages?conversation=${item.target_id}`;
    case "CONNECTION_REQUEST":
      return "/connections?tab=requests";
    case "MATCHED":
      return item.metadata?.alexander_id ? `/person/${item.metadata.alexander_id}` : "/connections?tab=matches";
    case "PROFILE_LIKED":
    case "PROFILE_VIEWED":
      return "/discover";
    case "EXPERIENCE_INVITE":
    case "EXPERIENCE_JOINED":
    case "EXPERIENCE_ACCEPTED":
    case "EXPERIENCE_MESSAGE":
    case "EXPERIENCE_UPDATE":
      return item.target_id ? `/experiences/${item.target_id}` : "/experiences";
    case "CONNECTION_ACCEPTED":
    case "NEW_FOLLOWER":
      return item.actor?.alexander_id ? `/person/${item.actor.alexander_id}` : "/notifications";
    default:
      return "/notifications";
  }
};

export const NotificationBell = () => {
  const { overview, refreshOverview } = useSocial();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(false);
  const unread = overview.unread_notifications || 0;

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const { data } = await api.get("/notifications", { params: { page: 1 } });
      setItems(data.items || []);
    } catch {
      setItems([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (open) load();
  }, [open, load]);

  const openItem = async (item) => {
    setOpen(false);
    try {
      if (!item.read) await api.post(`/notifications/${item.notification_id}/read`);
    } catch {
      /* a read receipt failure must never block navigation */
    }
    refreshOverview();
    navigate(notificationRoute(item));
  };

  return (
    <DropdownMenu open={open} onOpenChange={setOpen}>
      <DropdownMenuTrigger data-testid="notification-bell" aria-label="Notifications"
        className="relative rounded-full p-1.5 text-slate-400 transition-colors hover:text-gold-light">
        <Bell className="h-[18px] w-[18px]" />
        {unread > 0 && (
          <span data-testid="notification-unread-dot"
            className="mono absolute -right-1 -top-1 grid h-4 min-w-4 place-items-center rounded-full bg-gold px-1 text-[9px] font-semibold text-obsidian">
            {unread > 9 ? "9+" : unread}
          </span>
        )}
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end"
        className="w-[22rem] border-white/10 bg-[rgba(15,15,20,0.98)] p-0 backdrop-blur-xl">
        <div className="flex items-center justify-between border-b border-white/10 px-4 py-3">
          <p className="eyebrow">Notifications</p>
          <Link to="/notifications" onClick={() => setOpen(false)}
            data-testid="notification-see-all"
            className="mono text-[10px] uppercase tracking-[0.16em] text-slate-500 hover:text-gold-light">
            See all
          </Link>
        </div>
        <div className="max-h-80 overflow-y-auto">
          {loading && (
            <p className="px-4 py-6 text-sm text-slate-500" data-testid="notification-loading">Loading…</p>
          )}
          {!loading && items.length === 0 && (
            <p className="px-4 py-6 text-sm text-slate-500" data-testid="notification-empty">
              Nothing yet. Your digital life is quiet.
            </p>
          )}
          {!loading && items.map((item) => (
            <button key={item.notification_id} type="button" onClick={() => openItem(item)}
              data-testid={`notification-item-${item.notification_id}`}
              className={cn(
                "flex w-full items-start gap-3 border-b border-white/5 px-4 py-3 text-left transition-colors hover:bg-white/[0.03]",
                !item.read && "bg-gold/[0.04]"
              )}>
              <AvatarOrb src={item.actor?.avatar_url} size="sm" testId="notification-actor-avatar" />
              <span className="min-w-0 flex-1">
                <span className="block text-xs text-slate-200">{item.message}</span>
                <span className="mono mt-1 block text-[10px] uppercase tracking-[0.16em] text-slate-600">
                  {formatRelative(item.created_at)}
                </span>
              </span>
              {!item.read && <span className="mt-1 h-1.5 w-1.5 rounded-full bg-gold" aria-hidden="true" />}
            </button>
          ))}
        </div>
      </DropdownMenuContent>
    </DropdownMenu>
  );
};
