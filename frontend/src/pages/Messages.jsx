import React, { useCallback, useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Bell, BellOff, CalendarPlus, Lock, MessageSquare, Send, Smile, Sparkles, Trash2 } from "lucide-react";
import { ReportDialog } from "@/components/alexander/ReportDialog";
import { InviteToExperienceDialog } from "@/components/people/ExperienceUI";
import { Panel } from "@/components/alexander/Panel";
import { AvatarOrb } from "@/components/alexander/AvatarOrb";
import { PresenceDot } from "@/components/alexander/PresenceDot";
import { EmptyState, ErrorState, InlineLoader } from "@/components/alexander/States";
import { Textarea } from "@/components/ui/textarea";
import { Button } from "@/components/ui/button";
import { api, apiMessage } from "@/lib/api";
import { useSocial } from "@/context/SocialContext";
import { formatRelative } from "@/lib/format";
import { cn } from "@/lib/utils";
import { toast } from "sonner";

const THREAD_POLL_MS = 20000;
const REACTIONS = ["❤️", "😂", "😮", "👍", "🔥", "🙏"];

function newReference() {
  return `msg-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

export default function Messages() {
  const [params, setParams] = useSearchParams();
  const { refreshOverview } = useSocial();
  const conversationParam = params.get("conversation");
  const citizenParam = params.get("citizen");

  const [conversations, setConversations] = useState([]);
  const [active, setActive] = useState(null);
  const [messages, setMessages] = useState([]);
  const [draft, setDraft] = useState("");
  const [maxLength, setMaxLength] = useState(2000);
  const [loadingList, setLoadingList] = useState(true);
  const [loadingThread, setLoadingThread] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const bottom = useRef(null);
  const [context, setContext] = useState(null);
  const [inviting, setInviting] = useState(false);
  const [pickerFor, setPickerFor] = useState(null);
  const starterParam = params.get("starter");
  const activeId = active?.citizen?.alexander_id;

  useEffect(() => {
    setContext(null);
    if (!activeId) return;
    api.get(`/people/${activeId}/chat-context`).then(({ data }) => setContext(data)).catch(() => {});
  }, [activeId]);

  useEffect(() => {
    if (starterParam && activeId) setDraft((d) => d || starterParam);
  }, [starterParam, activeId]);

  const react = async (message, emoji) => {
    setPickerFor(null);
    try {
      const { data } = await api.post(`/messages/${message.message_id}/reactions`,
        { emoji: message.my_reaction === emoji ? null : emoji });
      setMessages((list) => list.map((m) => (m.message_id === data.message_id ? data : m)));
    } catch (err) { toast.error(apiMessage(err)); }
  };

  const removeMessage = async (message) => {
    try {
      await api.delete(`/messages/${message.message_id}`);
      setMessages((list) => list.map((m) => (m.message_id === message.message_id ? { ...m, deleted: true, content: null, reactions: {} } : m)));
    } catch (err) { toast.error(apiMessage(err)); }
  };

  const toggleMute = async () => {
    try {
      const { data } = await api.post(`/conversations/${active.conversation_id}/mute`, { muted: !active.muted });
      setActive((a) => ({ ...a, muted: data.muted }));
      toast.success(data.muted ? "Conversation muted." : "Notifications back on.");
    } catch (err) { toast.error(apiMessage(err)); }
  };

  const loadConversations = useCallback(async () => {
    setLoadingList(true);
    try {
      const { data } = await api.get("/conversations");
      setConversations(data.items || []);
      setMaxLength(data.message_max_length || 2000);
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setLoadingList(false);
    }
  }, []);

  useEffect(() => { loadConversations(); }, [loadConversations]);

  const openConversation = useCallback(async (conversationId) => {
    setLoadingThread(true);
    try {
      const [{ data: conversation }, { data: thread }] = await Promise.all([
        api.get(`/conversations/${conversationId}`),
        api.get(`/conversations/${conversationId}/messages`),
      ]);
      setActive(conversation);
      setMessages(thread.items || []);
      setMaxLength(thread.message_max_length || maxLength);
      refreshOverview();
    } catch (err) {
      toast.error(apiMessage(err));
      setActive(null);
    } finally {
      setLoadingThread(false);
    }
  }, [maxLength, refreshOverview]);

  // Opening a citizen from their profile resolves the private thread.
  useEffect(() => {
    (async () => {
      if (conversationParam) {
        await openConversation(conversationParam);
        return;
      }
      if (citizenParam) {
        try {
          const { data } = await api.get(`/conversations/with/${citizenParam}`);
          const updated = new URLSearchParams(params);
          updated.delete("citizen");
          updated.set("conversation", data.conversation_id);
          setParams(updated, { replace: true });
        } catch (err) {
          toast.error(apiMessage(err));
        }
      }
    })();
    // Intentionally keyed only to the URL params: re-running on every render of the
    // callbacks/params object would re-open the thread in a loop.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [conversationParam, citizenParam]);

  useEffect(() => {
    if (!active?.conversation_id) return undefined;
    const timer = setInterval(async () => {
      try {
        const { data } = await api.get(`/conversations/${active.conversation_id}/messages`);
        setMessages(data.items || []);
      } catch {
        /* silent refresh */
      }
    }, THREAD_POLL_MS);
    return () => clearInterval(timer);
  }, [active?.conversation_id]);

  useEffect(() => {
    bottom.current?.scrollIntoView({ block: "end" });
  }, [messages]);

  const select = (conversationId) => {
    const updated = new URLSearchParams(params);
    updated.set("conversation", conversationId);
    setParams(updated, { replace: true });
  };

  const send = async (event) => {
    event?.preventDefault();
    const content = draft.trim();
    if (!content || !active) return;
    setSending(true);
    try {
      await api.post("/messages", {
        conversation_id: active.conversation_id,
        content,
        client_reference: newReference(),
      });
      setDraft("");
      const { data } = await api.get(`/conversations/${active.conversation_id}/messages`);
      setMessages(data.items || []);
      await Promise.all([loadConversations(), refreshOverview()]);
    } catch (err) {
      toast.error(apiMessage(err));
    } finally {
      setSending(false);
    }
  };

  if (error) return <ErrorState message={error} onRetry={loadConversations} testId="messages-error" />;

  return (
    <div data-testid="messages-page" className="space-y-8">
      <section>
        <p className="eyebrow mb-3">Private</p>
        <h1 className="display text-3xl text-slate-100 sm:text-4xl">Messages</h1>
        <p className="mt-3 max-w-2xl text-sm text-slate-400">
          Conversations between Alexander citizens are private. Only you and the other citizen can
          read them.
        </p>
      </section>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[22rem_1fr]">
        <Panel className="p-0" testId="conversation-list-card">
          <div className="border-b border-white/10 px-5 py-4">
            <p className="eyebrow">Conversations</p>
          </div>
          {loadingList ? (
            <div className="px-5"><InlineLoader label="Loading conversations…" /></div>
          ) : conversations.length ? (
            <ul className="max-h-[32rem] divide-y divide-white/5 overflow-y-auto"
              data-testid="conversation-list">
              {conversations.map((conversation) => (
                <li key={conversation.conversation_id}>
                  <button type="button" onClick={() => select(conversation.conversation_id)}
                    data-testid={`conversation-item-${conversation.conversation_id}`}
                    className={cn(
                      "flex w-full items-start gap-3 px-5 py-4 text-left transition-colors hover:bg-white/[0.03]",
                      active?.conversation_id === conversation.conversation_id && "bg-gold/[0.06]"
                    )}>
                    <AvatarOrb src={conversation.citizen?.avatar_url} size="sm" />
                    <span className="min-w-0 flex-1">
                      <span className="mono block truncate text-xs text-gold-light">
                        {conversation.citizen?.alexander_id || "Citizen"}
                      </span>
                      <span className="mt-1 block truncate text-[11px] text-slate-500">
                        {conversation.last_message_mine ? "You: " : ""}
                        {conversation.last_message_preview || "No messages yet"}
                      </span>
                      <span className="mono mt-1 block text-[10px] uppercase tracking-[0.16em] text-slate-600">
                        {formatRelative(conversation.last_message_at)}
                      </span>
                    </span>
                    {conversation.unread > 0 && (
                      <span className="mono grid h-5 min-w-5 place-items-center rounded-full bg-gold px-1.5 text-[10px] font-semibold text-obsidian"
                        data-testid={`conversation-unread-${conversation.conversation_id}`}>
                        {conversation.unread}
                      </span>
                    )}
                  </button>
                </li>
              ))}
            </ul>
          ) : (
            <div className="p-5">
              <EmptyState title="No conversations yet."
                message="Connect or match with someone, then start a conversation."
                icon={MessageSquare} testId="conversation-list-empty" />
            </div>
          )}
        </Panel>

        <Panel className="flex min-h-[32rem] flex-col p-0" testId="conversation-thread-card">
          {!active ? (
            <div className="grid flex-1 place-items-center p-8">
              <EmptyState title="Select a conversation."
                message="Your private conversations appear here."
                icon={MessageSquare} testId="conversation-thread-empty" />
            </div>
          ) : (
            <>
              <header className="flex items-center gap-3 border-b border-white/10 px-5 py-4">
                <AvatarOrb src={active.citizen?.avatar_url} size="sm" />
                <div className="min-w-0 flex-1">
                  <Link to={`/person/${active.citizen?.alexander_id}`}
                    data-testid="thread-citizen-link"
                    className="mono block truncate text-sm text-gold-light hover:underline">
                    {active.citizen?.alexander_id}
                  </Link>
                  <div className="mt-1 flex items-center gap-3">
                    {active.citizen?.presence && (
                      <PresenceDot status={active.citizen.presence} label={active.citizen.presence_label} />
                    )}
                    {active.citizen?.location?.city && (
                      <span className="mono text-[10px] uppercase tracking-[0.16em] text-slate-600">
                        {active.citizen.location.city}
                      </span>
                    )}
                  </div>
                </div>
                <div className="flex items-center gap-1.5" data-testid="thread-actions">
                  {context?.can_invite && (
                    <button type="button" onClick={() => setInviting(true)} title="Invite to an experience" data-testid="thread-invite-experience"
                      className="grid h-9 w-9 place-items-center rounded-full border border-gold/40 bg-gold/[0.08] text-gold-deep"><CalendarPlus className="h-4 w-4" /></button>
                  )}
                  <button type="button" onClick={toggleMute} title={active.muted ? "Unmute" : "Mute"} data-testid="thread-mute"
                    className="grid h-9 w-9 place-items-center rounded-full border border-[#1a1509]/10 text-slate-500">{active.muted ? <BellOff className="h-4 w-4" /> : <Bell className="h-4 w-4" />}</button>
                  {activeId && <ReportDialog alexanderId={activeId} />}
                </div>
              </header>
              {(context?.in_common?.length > 0 || context?.common_interests?.length > 0) && (
                <div data-testid="thread-shared-interests" className="border-b border-[#1a1509]/[0.06] bg-[#faf7f1] px-5 py-3 text-[13px] text-slate-300">
                  <Sparkles className="mr-1 inline h-4 w-4 text-gold-deep" />{context.in_common?.length > 1 ? `${context.in_common.length} things in common: ` : "You both like "}<span className="font-semibold">{context.in_common?.length > 1 ? context.in_common.slice(0, 4).map((x) => x.label).join(" · ") : context.common_interests.slice(0, 3).join(", ")}</span>
                  {context.matched && <span className="ml-2 rounded-full bg-date-pale px-2 py-0.5 text-[11px] font-semibold text-date-deep">Matched</span>}
                </div>
              )}

              <div className="flex-1 space-y-4 overflow-y-auto px-5 py-6" data-testid="thread-messages">
                {loadingThread && <InlineLoader label="Opening conversation…" />}
                {!loadingThread && messages.length === 0 && (
                  <EmptyState title="No messages yet."
                    message="Say hello — try one of the conversation starters below."
                    testId="thread-messages-empty" />
                )}
                {messages.map((message) => (
                  <div key={message.message_id}
                    data-testid={`thread-message-${message.message_id}`}
                    className={cn("flex", message.mine ? "justify-end" : "justify-start")}>
                    <div className={cn(
                      "max-w-[80%] rounded-lg border px-4 py-3",
                      message.mine
                        ? "border-gold/25 bg-gold/[0.08] text-slate-100"
                        : "border-[#1a1509]/[0.07] bg-[#ffffff] text-slate-200"
                    , "group relative")}>
                      <p className="whitespace-pre-wrap break-words text-sm">
                        {message.deleted ? <span className="italic text-slate-500">Message removed</span>
                          : message.content}
                      </p>
                      <p className="mono mt-2 text-[10px] uppercase tracking-[0.16em] text-slate-600">
                        {formatRelative(message.created_at)}
                      </p>
                      {!message.deleted && Object.keys(message.reactions || {}).length > 0 && (
                        <div className="mt-2 flex flex-wrap gap-1">
                          {Object.entries(message.reactions).map(([emoji, count]) => (
                            <button key={emoji} type="button" onClick={() => react(message, emoji)}
                              className={cn("rounded-full border px-1.5 py-0.5 text-[11px]", message.my_reaction === emoji ? "border-gold bg-gold/[0.12]" : "border-[#1a1509]/10 bg-[#ffffff]")}>
                              {emoji} {count}
                            </button>
                          ))}
                        </div>
                      )}
                      {!message.deleted && (
                        <div className={cn("absolute -top-3 hidden gap-1 group-hover:flex", message.mine ? "left-2" : "right-2")}>
                          <button type="button" aria-label="React" onClick={() => setPickerFor(pickerFor === message.message_id ? null : message.message_id)}
                            data-testid={`message-react-${message.message_id}`} className="grid h-6 w-6 place-items-center rounded-full border border-[#1a1509]/10 bg-[#ffffff] text-slate-500"><Smile className="h-3.5 w-3.5" /></button>
                          {message.mine && (
                            <button type="button" aria-label="Delete message" onClick={() => removeMessage(message)}
                              className="grid h-6 w-6 place-items-center rounded-full border border-[#1a1509]/10 bg-[#ffffff] text-slate-500"><Trash2 className="h-3.5 w-3.5" /></button>
                          )}
                        </div>
                      )}
                      {pickerFor === message.message_id && (
                        <div className="absolute -top-10 z-10 flex gap-1 rounded-full border border-[#1a1509]/10 bg-[#ffffff] px-2 py-1 shadow-lg">
                          {REACTIONS.map((emoji) => (
                            <button key={emoji} type="button" onClick={() => react(message, emoji)} className="text-lg transition hover:scale-125">{emoji}</button>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                ))}
                <div ref={bottom} />
              </div>

              <footer className="border-t border-white/10 px-5 py-4">
                {active.restricted || !active.can_message ? (
                  <p className="mono flex items-center gap-2 text-[10px] uppercase tracking-[0.16em] text-slate-500"
                    data-testid="thread-blocked-state">
                    <Lock className="h-3 w-3" aria-hidden="true" />
                    Messaging isn’t available with this person yet — connect or match first.
                  </p>
                ) : (
                  <>
                  {(context?.starters_explained?.length > 0 || context?.conversation_starters?.length > 0) && messages.length < 4 && (
                    <div className="mb-3 flex gap-2 overflow-x-auto pb-1 no-scrollbar" data-testid="thread-starters">
                      {(context.starters_explained?.length ? context.starters_explained : context.conversation_starters.map((t) => ({ text: t }))).map((st) => (
                        <button key={st.text} type="button" onClick={() => setDraft(st.text)} title={st.because || ""}
                          className="shrink-0 rounded-2xl border border-gold/30 bg-[#faf7f1] px-3 py-1.5 text-left text-[12px] text-slate-300 hover:border-gold">
                          <span className="block whitespace-nowrap">“{st.text}”</span>{st.because && <span className="block text-[10px] text-slate-500">{st.because}</span>}
                        </button>
                      ))}
                    </div>
                  )}
                  <form onSubmit={send} className="flex items-end gap-3">
                    <Textarea value={draft} onChange={(event) => setDraft(event.target.value)}
                      maxLength={maxLength} rows={2} placeholder="Write a message…"
                      aria-label="Message" data-testid="message-composer-input"
                      onKeyDown={(event) => {
                        if (event.key === "Enter" && !event.shiftKey) send(event);
                      }}
                      className="min-h-[52px] flex-1 border-white/10 bg-white/[0.03] text-slate-100" />
                    <Button type="submit" disabled={sending || !draft.trim()}
                      data-testid="message-send-button"
                      className="h-11 rounded-full bg-gold px-6 text-obsidian hover:bg-gold-light active:scale-95">
                      <Send className="h-4 w-4" aria-hidden="true" />
                      <span className="sr-only">Send</span>
                    </Button>
                  </form>
                  </>
                )}
              </footer>
            </>
          )}
        </Panel>
      </div>
      {activeId && <InviteToExperienceDialog open={inviting} onOpenChange={setInviting} alexanderId={activeId} />}
    </div>
  );
}
