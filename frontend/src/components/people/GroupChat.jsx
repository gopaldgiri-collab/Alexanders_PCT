import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { Ban, Bell, BellOff, Send, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { api, apiMessage } from "@/lib/api";
import { ReportDialog } from "@/components/alexander/ReportDialog";
import { PersonPhoto } from "@/components/people/PeopleUI";
import { formatRelative } from "@/lib/format";
import { cn } from "@/lib/utils";

const POLL_MS = 15000;

/** Experience group chat — stored in the existing messaging collections. */
export const GroupChat = ({ experienceId, onLeft }) => {
  const [chat, setChat] = useState(null);
  const [draft, setDraft] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const bottom = useRef(null);

  const load = useCallback(async () => {
    try { const { data } = await api.get(`/experiences/${experienceId}/chat`); setChat(data); setError(""); }
    catch (err) { setError(apiMessage(err)); }
  }, [experienceId]);

  useEffect(() => {
    load();
    const t = setInterval(load, POLL_MS);
    return () => clearInterval(t);
  }, [load]);

  useEffect(() => { bottom.current?.scrollIntoView({ block: "end" }); }, [chat?.messages?.length]);

  const send = async (ev) => {
    ev.preventDefault();
    const content = draft.trim();
    if (!content) return;
    setSending(true);
    try {
      const { data } = await api.post(`/experiences/${experienceId}/chat`, { content, client_reference: `${Date.now()}` });
      setChat((c) => ({ ...c, messages: [...c.messages, data] }));
      setDraft("");
    } catch (err) { toast.error(apiMessage(err)); } finally { setSending(false); }
  };

  const remove = async (m) => {
    try {
      await api.delete(`/experiences/${experienceId}/chat/${m.message_id}`);
      setChat((c) => ({ ...c, messages: c.messages.map((x) => (x.message_id === m.message_id ? { ...x, deleted: true, content: null } : x)) }));
    } catch (err) { toast.error(apiMessage(err)); }
  };

  const toggleMute = async () => {
    try {
      const { data } = await api.post(`/experiences/${experienceId}/chat/mute`, { muted: !chat.muted });
      setChat((c) => ({ ...c, muted: data.muted }));
      toast.success(data.muted ? "Group chat muted." : "Notifications back on.");
    } catch (err) { toast.error(apiMessage(err)); }
  };

  const block = async (alexanderId) => {
    try {
      await api.post("/social/blocks", { alexander_id: alexanderId });
      toast.success(`${alexanderId} is blocked. You won't see each other's messages.`);
      load();
    } catch (err) { toast.error(apiMessage(err)); }
  };

  if (error && !chat) return <p className="rounded-2xl bg-[#ffffff] p-5 text-sm text-slate-500">{error}</p>;
  if (!chat) return null;

  return (
    <div className="grid gap-6 lg:grid-cols-[1fr_280px]">
      <section data-testid="group-chat" className="flex h-[520px] flex-col overflow-hidden rounded-3xl border border-[#1a1509]/[0.07] bg-[#ffffff]">
        <header className="flex items-center justify-between gap-3 border-b border-[#1a1509]/[0.06] px-5 py-4">
          <div className="min-w-0">
            <p className="truncate font-semibold text-slate-100">{chat.experience.title}</p>
            <p className="text-[12px] text-slate-500">Group chat · {chat.participants.length} people</p>
          </div>
          <button type="button" onClick={toggleMute} data-testid="group-chat-mute" title={chat.muted ? "Unmute" : "Mute"}
            className="grid h-9 w-9 place-items-center rounded-full border border-[#1a1509]/10 text-slate-500">
            {chat.muted ? <BellOff className="h-4 w-4" /> : <Bell className="h-4 w-4" />}
          </button>
        </header>
        <ol className="flex-1 space-y-3 overflow-y-auto bg-[#faf7f1] px-5 py-4" data-testid="group-chat-messages">
          {chat.messages.length === 0 && <li className="py-10 text-center text-sm text-slate-500">Say hello to the group and plan the details together.</li>}
          {chat.messages.map((m) => (
            <li key={m.message_id} className={cn("group flex gap-2", m.mine ? "justify-end" : "justify-start")}>
              {!m.mine && (
                <Link to={`/person/${m.sender?.alexander_id}`} className="mt-4 h-8 w-8 shrink-0 overflow-hidden rounded-full">
                  <PersonPhoto src={m.sender?.avatar_url} alt={m.sender?.alexander_id} rounded="rounded-full" />
                </Link>
              )}
              <div className="max-w-[78%]">
                {!m.mine && <p className="mb-0.5 text-[11px] font-semibold text-slate-400">{m.sender?.alexander_id}</p>}
                <div className={cn("relative rounded-2xl border px-3.5 py-2.5 text-sm",
                  m.mine ? "border-gold/30 bg-gold/[0.12] text-slate-100" : "border-[#1a1509]/[0.07] bg-[#ffffff] text-slate-200")}>
                  {m.deleted ? <span className="italic text-slate-500">Message deleted</span> : <span className="whitespace-pre-wrap break-words">{m.content}</span>}
                  <p className="mt-1 text-[10px] text-slate-500">{formatRelative(m.created_at)}</p>
                  {m.mine && !m.deleted && (
                    <button type="button" onClick={() => remove(m)} aria-label="Delete message"
                      className="absolute -left-8 top-2 hidden h-6 w-6 place-items-center rounded-full border border-[#1a1509]/10 bg-[#ffffff] text-slate-500 group-hover:grid"><Trash2 className="h-3.5 w-3.5" /></button>
                  )}
                </div>
              </div>
            </li>
          ))}
          <li ref={bottom} />
        </ol>
        <footer className="border-t border-[#1a1509]/[0.06] p-3">
          {chat.can_send ? (
            <form onSubmit={send} className="flex items-end gap-2">
              <textarea value={draft} onChange={(e) => setDraft(e.target.value)} rows={1} maxLength={2000} placeholder="Message the group…"
                onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(e); } }}
                data-testid="group-chat-input"
                className="max-h-32 min-h-[44px] flex-1 resize-none rounded-2xl border border-[#1a1509]/10 bg-[#ffffff] px-4 py-2.5 text-sm text-slate-100 outline-none focus:border-gold/60" />
              <button type="submit" disabled={sending || !draft.trim()} data-testid="group-chat-send"
                className="grid h-11 w-11 place-items-center rounded-full bg-gold text-obsidian disabled:opacity-50"><Send className="h-4 w-4" /></button>
            </form>
          ) : <p className="px-2 py-2 text-center text-[13px] text-slate-500">This experience has ended — the chat is read-only.</p>}
        </footer>
      </section>

      <aside data-testid="group-participants" className="rounded-3xl border border-[#1a1509]/[0.07] bg-[#ffffff] p-5">
        <h3 className="mb-3 text-[13px] font-bold uppercase tracking-[0.16em] text-gold-deep">Participants</h3>
        <ul className="space-y-3">
          {chat.participants.map((p) => (
            <li key={p.alexander_id} className="flex items-center gap-3">
              <Link to={`/person/${p.alexander_id}`} className="h-10 w-10 shrink-0 overflow-hidden rounded-full"><PersonPhoto src={p.avatar_url} alt={p.alexander_id} rounded="rounded-full" /></Link>
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-medium text-slate-100">{p.is_self ? "You" : p.alexander_id}</p>
                {p.is_host && <p className="text-[10px] font-semibold uppercase tracking-wide text-gold-deep">Host</p>}
              </div>
              {!p.is_self && (
                <div className="flex items-center gap-1">
                  <ReportDialog alexanderId={p.alexander_id} />
                  <button type="button" onClick={() => block(p.alexander_id)} title="Block" data-testid={`group-block-${p.alexander_id}`}
                    className="grid h-8 w-8 place-items-center rounded-full text-slate-500 hover:text-rose-700"><Ban className="h-4 w-4" /></button>
                </div>
              )}
            </li>
          ))}
        </ul>
        {onLeft && (
          <button type="button" onClick={onLeft} data-testid="group-leave"
            className="mt-5 w-full rounded-full border border-[#1a1509]/10 py-2.5 text-sm text-slate-400 hover:text-rose-700">Leave experience</button>
        )}
      </aside>
    </div>
  );
};
