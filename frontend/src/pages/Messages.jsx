import React, { useCallback, useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Lock, MessageSquare, Send } from "lucide-react";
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
                message="Connect with a citizen, then start a private conversation."
                icon={MessageSquare} testId="conversation-list-empty" />
            </div>
          )}
        </Panel>

        <Panel className="flex min-h-[32rem] flex-col p-0" testId="conversation-thread-card">
          {!active ? (
            <div className="grid flex-1 place-items-center p-8">
              <EmptyState title="Select a conversation."
                message="Your private messages with other Alexander citizens appear here."
                icon={MessageSquare} testId="conversation-thread-empty" />
            </div>
          ) : (
            <>
              <header className="flex items-center gap-3 border-b border-white/10 px-5 py-4">
                <AvatarOrb src={active.citizen?.avatar_url} size="sm" />
                <div className="min-w-0 flex-1">
                  <Link to={`/citizen/${active.citizen?.alexander_id}`}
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
              </header>

              <div className="flex-1 space-y-4 overflow-y-auto px-5 py-6" data-testid="thread-messages">
                {loadingThread && <InlineLoader label="Opening conversation…" />}
                {!loadingThread && messages.length === 0 && (
                  <EmptyState title="No messages yet."
                    message="Say hello and begin a conversation inside Alexander."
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
                        : "border-white/[0.07] bg-[rgba(18,18,26,0.7)] text-slate-200"
                    )}>
                      <p className="whitespace-pre-wrap break-words text-sm">
                        {message.deleted ? <span className="italic text-slate-500">Message removed</span>
                          : message.content}
                      </p>
                      <p className="mono mt-2 text-[10px] uppercase tracking-[0.16em] text-slate-600">
                        {formatRelative(message.created_at)}
                      </p>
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
                    Messaging is not available with this citizen.
                  </p>
                ) : (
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
                )}
              </footer>
            </>
          )}
        </Panel>
      </div>
    </div>
  );
}
