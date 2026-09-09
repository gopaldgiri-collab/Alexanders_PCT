import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Check, Clock, MessageSquare, MoreHorizontal, ShieldOff, UserPlus, UserCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { ReportDialog } from "@/components/alexander/ReportDialog";
import { api, apiMessage } from "@/lib/api";
import { toast } from "sonner";
import { cn } from "@/lib/utils";

const pillBase =
  "mono inline-flex items-center justify-center gap-1.5 rounded-full border px-4 py-2 text-[10px] uppercase tracking-[0.16em] transition-colors disabled:opacity-50";

/**
 * Every button state is driven by the server-derived relationship object:
 * Follow / Following / Connect / Request Sent / Connected / Blocked / Message.
 */
export const RelationshipActions = ({ alexanderId, relationship, onChanged, size = "md" }) => {
  const navigate = useNavigate();
  const [busy, setBusy] = useState("");

  if (!relationship || relationship.is_self) return null;

  const run = async (key, action) => {
    setBusy(key);
    try {
      const { data } = await action();
      onChanged?.(data);
    } catch (err) {
      toast.error(apiMessage(err));
    } finally {
      setBusy("");
    }
  };

  const follow = () =>
    run("follow", () =>
      relationship.following
        ? api.delete(`/social/follow/${alexanderId}`)
        : api.post("/social/follow", { alexander_id: alexanderId })
    );

  const connect = () => {
    if (relationship.connection_status === "PENDING_OUTGOING") {
      return run("connect", () =>
        api.post(`/social/connections/${relationship.connection_id}/cancel`)
      );
    }
    if (relationship.connection_status === "PENDING_INCOMING") {
      return run("connect", () =>
        api.post(`/social/connections/${relationship.connection_id}/accept`)
      );
    }
    return run("connect", () => api.post("/social/connections", { alexander_id: alexanderId }));
  };

  const decline = () =>
    run("connect", () => api.post(`/social/connections/${relationship.connection_id}/decline`));

  const block = () =>
    run("block", () =>
      relationship.blocked
        ? api.delete(`/social/blocks/${alexanderId}`)
        : api.post("/social/blocks", { alexander_id: alexanderId })
    );

  const removeConnection = () =>
    run("connect", () => api.delete(`/social/connections/${alexanderId}`));

  if (relationship.blocked) {
    return (
      <div className="flex flex-wrap items-center gap-2" data-testid="relationship-blocked">
        <span className={cn(pillBase, "border-rose-400/30 text-rose-300")}>
          <ShieldOff className="h-3 w-3" aria-hidden="true" /> Blocked
        </span>
        <button type="button" onClick={block} disabled={busy === "block"}
          data-testid="relationship-unblock-button"
          className={cn(pillBase, "border-white/10 text-slate-400 hover:border-gold/30 hover:text-gold-light")}>
          {busy === "block" ? "…" : "Unblock"}
        </button>
      </div>
    );
  }

  const connectLabel = {
    ACCEPTED: "Connected",
    PENDING_OUTGOING: "Request Sent",
    PENDING_INCOMING: "Accept",
  }[relationship.connection_status] || "Connect";

  const ConnectIcon = {
    ACCEPTED: UserCheck,
    PENDING_OUTGOING: Clock,
    PENDING_INCOMING: Check,
  }[relationship.connection_status] || UserPlus;

  return (
    <div className={cn("flex flex-wrap items-center gap-2", size === "sm" && "gap-1.5")}
      data-testid={`relationship-actions-${alexanderId}`}>
      <button type="button" onClick={follow} disabled={busy === "follow" || !relationship.can_follow}
        data-testid="relationship-follow-button"
        className={cn(pillBase, relationship.following
          ? "border-gold/40 text-gold-light"
          : "border-white/12 text-slate-300 hover:border-gold/30 hover:text-gold-light")}>
        {relationship.following ? <UserCheck className="h-3 w-3" /> : <UserPlus className="h-3 w-3" />}
        {busy === "follow" ? "…" : relationship.following ? "Following" : "Follow"}
      </button>

      {relationship.connection_status !== "ACCEPTED" ? (
        <button type="button" onClick={connect} disabled={
          busy === "connect" ||
          (!relationship.can_connect && !relationship.connection_status)
        }
          data-testid="relationship-connect-button"
          className={cn(pillBase, relationship.connection_status
            ? "border-gold/30 text-gold-light"
            : "border-white/12 text-slate-300 hover:border-gold/30 hover:text-gold-light")}>
          <ConnectIcon className="h-3 w-3" aria-hidden="true" />
          {busy === "connect" ? "…" : connectLabel}
        </button>
      ) : (
        <span className={cn(pillBase, "border-gold/40 text-gold-light")} data-testid="relationship-connected">
          <UserCheck className="h-3 w-3" aria-hidden="true" /> Connected
        </span>
      )}

      {relationship.connection_status === "PENDING_INCOMING" && (
        <button type="button" onClick={decline} disabled={busy === "connect"}
          data-testid="relationship-decline-button"
          className={cn(pillBase, "border-white/10 text-slate-500 hover:text-slate-300")}>
          Decline
        </button>
      )}

      {relationship.can_message && (
        <Button onClick={() => navigate(`/messages?citizen=${alexanderId}`)}
          data-testid="relationship-message-button"
          className="h-9 rounded-full bg-gold px-5 text-[10px] uppercase tracking-[0.16em] text-obsidian hover:bg-gold-light active:scale-95">
          <MessageSquare className="mr-1.5 h-3 w-3" aria-hidden="true" /> Message
        </Button>
      )}

      <DropdownMenu>
        <DropdownMenuTrigger data-testid="relationship-more-trigger" aria-label="More citizen actions"
          className="rounded-full border border-white/10 p-2 text-slate-500 transition-colors hover:border-gold/25 hover:text-slate-300">
          <MoreHorizontal className="h-3.5 w-3.5" />
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end"
          className="w-52 border-white/10 bg-[rgba(15,15,20,0.97)] backdrop-blur-xl">
          {relationship.connection_status === "ACCEPTED" && (
            <>
              <DropdownMenuItem onClick={removeConnection} data-testid="relationship-remove-connection"
                className="text-slate-300">
                Remove connection
              </DropdownMenuItem>
              <DropdownMenuSeparator className="bg-white/10" />
            </>
          )}
          <DropdownMenuItem onClick={block} data-testid="relationship-block-button"
            className="text-rose-300">
            Block citizen
          </DropdownMenuItem>
          <DropdownMenuItem onSelect={(event) => event.preventDefault()} className="p-0">
            <div className="px-2 py-1.5">
              <ReportDialog alexanderId={alexanderId} targetType="CITIZEN" />
            </div>
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
    </div>
  );
};
