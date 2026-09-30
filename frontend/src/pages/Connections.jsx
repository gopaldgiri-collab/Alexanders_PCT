import { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Heart, MessageCircle } from "lucide-react";
import { toast } from "sonner";
import { api, apiMessage } from "@/lib/api";
import { useSocial } from "@/context/SocialContext";
import { ErrorState, InlineLoader } from "@/components/alexander/States";
import { PeopleGrid, PersonPhoto } from "@/components/people/PeopleUI";
import { cn } from "@/lib/utils";

const TABS = [
  { id: "connections", label: "Connections" },
  { id: "requests", label: "Requests" },
  { id: "matches", label: "Matches" },
];

const Row = ({ citizen, children, note }) => (
  <li className="flex items-center gap-4 px-4 py-3.5">
    <Link to={`/person/${citizen?.alexander_id}`} className="h-14 w-14 shrink-0 overflow-hidden rounded-2xl">
      <PersonPhoto src={citizen?.avatar_url} alt={citizen?.alexander_id} />
    </Link>
    <div className="min-w-0 flex-1">
      <Link to={`/person/${citizen?.alexander_id}`} className="block truncate font-semibold text-slate-100 hover:text-gold-deep">{citizen?.alexander_id}</Link>
      <p className="truncate text-[13px] text-slate-500">{note || citizen?.digital_title || citizen?.presence_label || "On Alexanders.life"}</p>
    </div>
    <div className="flex shrink-0 items-center gap-2">{children}</div>
  </li>
);

export default function Connections() {
  const [params, setParams] = useSearchParams();
  const tab = params.get("tab") || "connections";
  const { refreshOverview } = useSocial();
  const [data, setData] = useState(null);
  const [matches, setMatches] = useState(null);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setError("");
    try {
      const [c, m] = await Promise.all([api.get("/social/connections"), api.get("/matches").catch(() => ({ data: null }))]);
      setData(c.data); setMatches(m.data);
    } catch (err) { setError(apiMessage(err)); }
  }, []);
  useEffect(() => { load(); }, [load]);

  const respond = async (id, action) => {
    try {
      await api.post(`/social/connections/${id}/${action}`);
      toast.success(action === "accept" ? "You're connected — start a conversation." : "Done.");
      refreshOverview(); load();
    } catch (err) { toast.error(apiMessage(err)); }
  };

  const counts = { connections: data?.total || 0, requests: data?.incoming?.length || 0, matches: matches?.total || 0 };

  return (
    <div data-testid="connections-page" className="mx-auto max-w-5xl space-y-8">
      <header>
        <p className="eyebrow">Connections</p>
        <h1 className="display mt-2 text-3xl text-slate-100 sm:text-4xl">Your people</h1>
        <p className="mt-2 text-slate-400">Connections lead to conversations. Conversations lead to experiences.</p>
      </header>

      <nav className="flex gap-2 overflow-x-auto" aria-label="Connection tabs">
        {TABS.map((t) => (
          <button key={t.id} type="button" onClick={() => setParams({ tab: t.id })} data-testid={`connections-tab-${t.id}`}
            className={cn("whitespace-nowrap rounded-full px-5 py-2.5 text-sm font-semibold transition",
              tab === t.id ? "bg-[#1a1509] text-[#faf7f1]" : "border border-[#1a1509]/10 bg-[#ffffff] text-slate-300")}>
            {t.label}{counts[t.id] ? ` · ${counts[t.id]}` : ""}
          </button>
        ))}
      </nav>

      {error && <ErrorState message={error} onRetry={load} />}
      {!data && !error && <InlineLoader />}

      {data && tab === "connections" && (
        data.connections.length ? (
          <ul data-testid="connections-list" className="divide-y divide-[#1a1509]/[0.06] overflow-hidden rounded-3xl border border-[#1a1509]/[0.07] bg-[#ffffff]">
            {data.connections.map((c) => (
              <Row key={c.alexander_id} citizen={c}>
                <Link to={`/messages?citizen=${c.alexander_id}`} className="inline-flex items-center gap-1.5 rounded-full bg-[#1a1509] px-4 py-2 text-[13px] font-semibold text-[#faf7f1]"><MessageCircle className="h-4 w-4" /> Message</Link>
              </Row>
            ))}
          </ul>
        ) : <Empty text="No connections yet." cta="Discover people" to="/discover" />
      )}

      {data && tab === "requests" && (
        <div className="space-y-6">
          <div>
            <h2 className="mb-3 text-sm font-bold uppercase tracking-[0.16em] text-gold-deep">Waiting for you</h2>
            {data.incoming.length ? (
              <ul data-testid="requests-incoming" className="divide-y divide-[#1a1509]/[0.06] overflow-hidden rounded-3xl border border-[#1a1509]/[0.07] bg-[#ffffff]">
                {data.incoming.map((r) => (
                  <Row key={r.connection_id} citizen={r.citizen} note={r.message ? `“${r.message}”` : undefined}>
                    <button type="button" onClick={() => respond(r.connection_id, "accept")} data-testid={`request-accept-${r.connection_id}`} className="rounded-full bg-gold px-4 py-2 text-[13px] font-semibold text-obsidian">Accept</button>
                    <button type="button" onClick={() => respond(r.connection_id, "decline")} data-testid={`request-decline-${r.connection_id}`} className="rounded-full border border-[#1a1509]/10 px-4 py-2 text-[13px] text-slate-400">Decline</button>
                  </Row>
                ))}
              </ul>
            ) : <p className="rounded-2xl bg-[#ffffff] p-5 text-sm text-slate-500">No requests right now.</p>}
          </div>
          {data.outgoing.length > 0 && (
            <div>
              <h2 className="mb-3 text-sm font-bold uppercase tracking-[0.16em] text-slate-500">Sent</h2>
              <ul className="divide-y divide-[#1a1509]/[0.06] overflow-hidden rounded-3xl border border-[#1a1509]/[0.07] bg-[#ffffff]">
                {data.outgoing.map((r) => (
                  <Row key={r.connection_id} citizen={r.citizen} note="Request sent">
                    <button type="button" onClick={() => respond(r.connection_id, "cancel")} className="rounded-full border border-[#1a1509]/10 px-4 py-2 text-[13px] text-slate-400">Cancel</button>
                  </Row>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {tab === "matches" && (
        !matches ? (
          <div className="rounded-3xl border border-date/35 bg-[#ffffff] p-6 text-center">
            <Heart className="mx-auto h-7 w-7 text-date-deep" />
            <p className="mt-2 font-semibold text-slate-100">Matches appear when interest is mutual</p>
            <Link to="/profile?section=dating" className="mt-3 inline-flex rounded-full bg-date-deep px-5 py-2 text-sm font-semibold text-[#ffffff]">Set up dating</Link>
          </div>
        ) : (
          <div className="space-y-4">
            {matches.interest_received > 0 && (
              <p className="rounded-2xl bg-date-pale px-4 py-3 text-sm text-date-deep">{matches.interest_received} {matches.interest_received === 1 ? "person is" : "people are"} interested in you. Keep exploring Date mode — it could be mutual.</p>
            )}
            <PeopleGrid people={matches.items} mode="DATE" onRemove={false} testId="matches-grid"
              empty={<Empty text="No matches yet. Show interest in people you'd like to meet." cta="Explore Date mode" to="/discover?mode=DATE" />} />
          </div>
        )
      )}
    </div>
  );
}

const Empty = ({ text, cta, to }) => (
  <div className="rounded-3xl border border-dashed border-gold/40 bg-[#ffffff] p-10 text-center">
    <p className="text-slate-400">{text}</p>
    <Link to={to} className="mt-4 inline-flex rounded-full bg-gold px-5 py-2.5 text-sm font-semibold text-obsidian">{cta}</Link>
  </div>
);
