import React, { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { BellRing, CheckCheck } from "lucide-react";
import { Panel } from "@/components/alexander/Panel";
import { AvatarOrb } from "@/components/alexander/AvatarOrb";
import { EmptyState, ErrorState, InlineLoader } from "@/components/alexander/States";
import { notificationRoute } from "@/components/alexander/NotificationBell";
import { Button } from "@/components/ui/button";
import { api, apiMessage } from "@/lib/api";
import { useSocial } from "@/context/SocialContext";
import { formatRelative } from "@/lib/format";
import { cn } from "@/lib/utils";
import { toast } from "sonner";

const TYPE_LABELS = {
  CONNECTION_REQUEST: "Connection request",
  CONNECTION_ACCEPTED: "Connection accepted",
  NEW_FOLLOWER: "New follower",
  NEW_MESSAGE: "New message",
  BADGE_EARNED: "Badge earned",
  REPORT_UPDATE: "Report update",
  SYSTEM: "Alexanders.life",
  PROFILE_VIEWED: "Profile view",
  PROFILE_LIKED: "Someone likes you",
  MATCHED: "It's a match",
  EXPERIENCE_INVITE: "Experience invitation",
  EXPERIENCE_JOINED: "Someone joined your experience",
  EXPERIENCE_ACCEPTED: "Invitation accepted",
  EXPERIENCE_MESSAGE: "Experience group chat",
  EXPERIENCE_UPDATE: "Experience update",
};

export default function NotificationsPage() {
  const navigate = useNavigate();
  const { refreshOverview } = useSocial();
  const [data, setData] = useState(null);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const { data: payload } = await api.get("/notifications", { params: { page } });
      setData(payload);
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setLoading(false);
    }
  }, [page]);

  useEffect(() => { load(); }, [load]);

  const markAll = async () => {
    try {
      await api.post("/notifications/read-all");
      toast.success("All notifications marked as read.");
      await Promise.all([load(), refreshOverview()]);
    } catch (err) {
      toast.error(apiMessage(err));
    }
  };

  const open = async (item) => {
    try {
      if (!item.read) await api.post(`/notifications/${item.notification_id}/read`);
    } catch {
      /* navigation must not depend on the read receipt */
    }
    refreshOverview();
    navigate(notificationRoute(item));
  };

  return (
    <div data-testid="notifications-page" className="space-y-8">
      <section className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="eyebrow mb-3">Your digital life</p>
          <h1 className="display text-3xl text-slate-100 sm:text-4xl">Notifications</h1>
          {data?.unread > 0 && (
            <p className="mono mt-3 text-[10px] uppercase tracking-[0.18em] text-gold-light"
              data-testid="notifications-unread-count">
              {data.unread} unread
            </p>
          )}
        </div>
        <Button onClick={markAll} variant="outline" data-testid="notifications-mark-all"
          className="h-11 rounded-full border-gold/30 bg-transparent text-gold-light hover:border-gold/60">
          <CheckCheck className="mr-2 h-4 w-4" aria-hidden="true" /> Mark all as read
        </Button>
      </section>

      {loading && <InlineLoader label="Loading notifications…" />}
      {!loading && error && <ErrorState message={error} onRetry={load} testId="notifications-error" />}

      {!loading && !error && (
        <Panel className="p-0" testId="notifications-card">
          {data?.items?.length ? (
            <ul className="divide-y divide-white/5" data-testid="notifications-list">
              {data.items.map((item) => (
                <li key={item.notification_id}>
                  <button type="button" onClick={() => open(item)}
                    data-testid={`notifications-item-${item.notification_id}`}
                    className={cn(
                      "flex w-full items-start gap-4 px-5 py-4 text-left transition-colors hover:bg-white/[0.03]",
                      !item.read && "bg-gold/[0.04]"
                    )}>
                    <AvatarOrb src={item.actor?.avatar_url} size="sm" />
                    <span className="min-w-0 flex-1">
                      <span className="mono block text-[10px] uppercase tracking-[0.16em] text-slate-600">
                        {TYPE_LABELS[item.notification_type] || item.notification_type}
                      </span>
                      <span className="mt-1 block text-sm text-slate-200">{item.message}</span>
                      <span className="mono mt-1 block text-[10px] uppercase tracking-[0.16em] text-slate-600">
                        {formatRelative(item.created_at)}
                      </span>
                    </span>
                    {!item.read && <span className="mt-2 h-1.5 w-1.5 rounded-full bg-gold" aria-hidden="true" />}
                  </button>
                </li>
              ))}
            </ul>
          ) : (
            <div className="p-6">
              <EmptyState title="No notifications yet."
                message="Follows, connection requests and messages will appear here."
                icon={BellRing} testId="notifications-empty" />
            </div>
          )}

          {(page > 1 || data?.has_more) && (
            <div className="flex items-center justify-end gap-2 border-t border-white/10 px-5 py-4">
              <button type="button" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}
                data-testid="notifications-prev"
                className="mono rounded-full border border-white/10 px-4 py-2 text-[10px] uppercase tracking-[0.16em] text-slate-400 disabled:opacity-40">
                Previous
              </button>
              <button type="button" disabled={!data?.has_more} onClick={() => setPage((p) => p + 1)}
                data-testid="notifications-next"
                className="mono rounded-full border border-white/10 px-4 py-2 text-[10px] uppercase tracking-[0.16em] text-slate-400 disabled:opacity-40">
                Next
              </button>
            </div>
          )}
        </Panel>
      )}
    </div>
  );
}
