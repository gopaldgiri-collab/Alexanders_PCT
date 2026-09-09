import React, { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Search, Users, Compass, UserPlus } from "lucide-react";
import { Panel, PanelHeading } from "@/components/alexander/Panel";
import { CitizenCard } from "@/components/alexander/CitizenCard";
import { AvatarOrb } from "@/components/alexander/AvatarOrb";
import { EmptyState, ErrorState, InlineLoader } from "@/components/alexander/States";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { api, apiMessage } from "@/lib/api";
import { useSocial } from "@/context/SocialContext";
import { formatRelative } from "@/lib/format";
import { cn } from "@/lib/utils";
import { toast } from "sonner";

const TABS = [
  { id: "discover", label: "Discover", icon: Compass },
  { id: "directory", label: "Directory", icon: Search },
  { id: "connections", label: "Connections", icon: Users },
  { id: "requests", label: "Requests", icon: UserPlus },
];

const CATEGORIES = [
  { value: "ALL", label: "All citizens" },
  { value: "NEARBY", label: "Nearby" },
  { value: "RECENTLY_JOINED", label: "New citizens" },
  { value: "RECENTLY_ACTIVE", label: "Recently active" },
  { value: "EXPLORERS", label: "Explorers" },
  { value: "COLLECTORS", label: "Collectors" },
  { value: "PROPERTY_OWNERS", label: "Property owners" },
  { value: "POPULAR", label: "Popular" },
];

const SECTION_LABELS = {
  nearby: "Citizens near you",
  recently_joined: "New to Alexander",
  recently_active: "Recently active",
  explorers: "Explorers",
  collectors: "Collectors",
  popular: "Popular citizens",
  property_owners: "Property owners",
};

function Section({ title, items, onChanged }) {
  if (!items?.length) return null;
  return (
    <section data-testid={`discover-section-${title}`}>
      <p className="eyebrow mb-5">{title}</p>
      <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
        {items.map((citizen) => (
          <CitizenCard key={citizen.alexander_id} citizen={citizen} onChanged={onChanged} />
        ))}
      </div>
    </section>
  );
}

export default function Citizens() {
  const [params, setParams] = useSearchParams();
  const { refreshOverview } = useSocial();
  const tab = TABS.some((t) => t.id === params.get("tab")) ? params.get("tab") : "discover";

  const [discover, setDiscover] = useState(null);
  const [directory, setDirectory] = useState(null);
  const [connections, setConnections] = useState(null);
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("ALL");
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const setTab = (next) => {
    const updated = new URLSearchParams(params);
    updated.set("tab", next);
    setParams(updated, { replace: true });
  };

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      if (tab === "discover") {
        const { data } = await api.get("/citizens/discover");
        setDiscover(data);
      } else if (tab === "directory") {
        const { data } = await api.get("/citizens", {
          params: { q: query || undefined, category, page },
        });
        setDirectory(data);
      } else {
        const { data } = await api.get("/social/connections");
        setConnections(data);
      }
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setLoading(false);
    }
  }, [tab, query, category, page]);

  useEffect(() => { load(); }, [load]);

  const respond = async (connectionId, action) => {
    try {
      await api.post(`/social/connections/${connectionId}/${action}`);
      toast.success(action === "accept" ? "Connection accepted." : "Request updated.");
      await Promise.all([load(), refreshOverview()]);
    } catch (err) {
      toast.error(apiMessage(err));
    }
  };

  const currentCity = discover?.city?.name;

  return (
    <div data-testid="citizens-page" className="space-y-10">
      <section>
        <p className="eyebrow mb-3">Digital society</p>
        <h1 className="display text-3xl text-slate-100 sm:text-4xl">Citizens</h1>
        <p className="mt-3 max-w-2xl text-sm text-slate-400">
          Millions of anonymous citizens live their own digital lives inside Alexander. Explore who
          is near you, follow their journeys and build your connections.
        </p>
        {currentCity && (
          <p className="mono mt-4 text-[10px] uppercase tracking-[0.18em] text-gold-light"
            data-testid="citizens-city-population">
            {currentCity} · {discover?.citizen_count?.toLocaleString?.() ?? discover?.citizen_count} citizens
          </p>
        )}
      </section>

      <nav aria-label="Citizen sections" className="flex flex-wrap gap-2">
        {TABS.map((item) => (
          <button key={item.id} type="button" onClick={() => setTab(item.id)}
            data-testid={`citizens-tab-${item.id}`} aria-pressed={tab === item.id}
            className={cn(
              "mono inline-flex items-center gap-2 rounded-full border px-4 py-2 text-[10px] uppercase tracking-[0.18em] transition-colors",
              tab === item.id ? "border-gold/50 text-gold-light"
                : "border-white/10 text-slate-500 hover:border-gold/25 hover:text-slate-300"
            )}>
            <item.icon className="h-3 w-3" aria-hidden="true" /> {item.label}
          </button>
        ))}
      </nav>

      {loading && <InlineLoader label="Reading the citizen registry…" />}
      {!loading && error && <ErrorState message={error} onRetry={load} testId="citizens-error" />}

      {!loading && !error && tab === "discover" && (
        <div className="space-y-12" data-testid="citizens-discover">
          {Object.entries(discover?.sections || {}).every(([, items]) => !items?.length) ? (
            <EmptyState title="No citizens to discover yet."
              message="As more citizens enter Alexander, this is where you will meet them."
              testId="citizens-discover-empty" />
          ) : (
            Object.entries(discover?.sections || {}).map(([key, items]) => (
              <Section key={key} title={SECTION_LABELS[key] || key} items={items} onChanged={load} />
            ))
          )}
          <p className="text-xs text-slate-600" data-testid="citizens-disclaimer">{discover?.disclaimer}</p>
        </div>
      )}

      {!loading && !error && tab === "directory" && (
        <div className="space-y-8" data-testid="citizens-directory">
          <form className="flex flex-wrap gap-3"
            onSubmit={(event) => { event.preventDefault(); setPage(1); load(); }}>
            <div className="relative flex-1 min-w-[220px]">
              <Search className="absolute left-4 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" aria-hidden="true" />
              <Input value={query} onChange={(event) => setQuery(event.target.value)}
                placeholder="Search by Alexander ID or title"
                aria-label="Search citizens" maxLength={60} data-testid="citizens-search-input"
                className="h-11 border-white/10 bg-white/[0.03] pl-11 text-slate-100" />
            </div>
            <Button type="submit" data-testid="citizens-search-button"
              className="h-11 rounded-full bg-gold px-7 text-obsidian hover:bg-gold-light active:scale-95">
              Search
            </Button>
          </form>

          <div className="flex flex-wrap gap-2">
            {CATEGORIES.map((option) => (
              <button key={option.value} type="button"
                data-testid={`citizens-category-${option.value}`}
                onClick={() => { setCategory(option.value); setPage(1); }}
                aria-pressed={category === option.value}
                className={cn(
                  "mono rounded-full border px-4 py-1.5 text-[10px] uppercase tracking-[0.18em] transition-colors",
                  category === option.value ? "border-gold/50 text-gold-light"
                    : "border-white/10 text-slate-500 hover:border-gold/25 hover:text-slate-300"
                )}>
                {option.label}
              </button>
            ))}
          </div>

          {directory?.items?.length ? (
            <>
              <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3"
                data-testid="citizens-directory-grid">
                {directory.items.map((citizen) => (
                  <CitizenCard key={citizen.alexander_id} citizen={citizen} onChanged={load} />
                ))}
              </div>
              <div className="flex items-center justify-between gap-4">
                <p className="mono text-[10px] uppercase tracking-[0.16em] text-slate-600">
                  {directory.total} citizen{directory.total === 1 ? "" : "s"}
                </p>
                <div className="flex gap-2">
                  <button type="button" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}
                    data-testid="citizens-prev-page"
                    className="mono rounded-full border border-white/10 px-4 py-2 text-[10px] uppercase tracking-[0.16em] text-slate-400 disabled:opacity-40">
                    Previous
                  </button>
                  <button type="button" disabled={!directory.has_more} onClick={() => setPage((p) => p + 1)}
                    data-testid="citizens-next-page"
                    className="mono rounded-full border border-white/10 px-4 py-2 text-[10px] uppercase tracking-[0.16em] text-slate-400 disabled:opacity-40">
                    Next
                  </button>
                </div>
              </div>
            </>
          ) : (
            <EmptyState title="No citizens match this search."
              message="Citizens who keep a private profile do not appear in the directory."
              testId="citizens-directory-empty" />
          )}
        </div>
      )}

      {!loading && !error && (tab === "connections" || tab === "requests") && (
        <div className="space-y-10" data-testid="citizens-connections">
          <Panel testId="connection-requests-card">
            <PanelHeading eyebrow="Incoming" title="Connection requests"
              description="Accept a request to open private messaging with that citizen." />
            {connections?.incoming?.length ? (
              <ul className="space-y-4" data-testid="connection-requests-list">
                {connections.incoming.map((entry) => (
                  <li key={entry.connection_id}
                    className="flex flex-wrap items-center gap-4 border-b border-white/5 pb-4">
                    <AvatarOrb src={entry.citizen?.avatar_url} size="sm" />
                    <div className="min-w-0 flex-1">
                      <p className="mono text-xs text-gold-light">{entry.citizen?.alexander_id}</p>
                      <p className="text-[11px] text-slate-500">
                        {entry.citizen?.digital_title || "Citizen"} · {formatRelative(entry.requested_at)}
                      </p>
                      {entry.message && <p className="mt-1 text-xs text-slate-400">{entry.message}</p>}
                    </div>
                    <div className="flex gap-2">
                      <Button onClick={() => respond(entry.connection_id, "accept")}
                        data-testid={`connection-accept-${entry.connection_id}`}
                        className="h-9 rounded-full bg-gold px-5 text-[10px] uppercase tracking-[0.16em] text-obsidian hover:bg-gold-light">
                        Accept
                      </Button>
                      <button type="button" onClick={() => respond(entry.connection_id, "decline")}
                        data-testid={`connection-decline-${entry.connection_id}`}
                        className="mono rounded-full border border-white/10 px-4 py-2 text-[10px] uppercase tracking-[0.16em] text-slate-400 hover:text-slate-200">
                        Decline
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            ) : (
              <EmptyState title="No pending requests." testId="connection-requests-empty" />
            )}
          </Panel>

          {connections?.outgoing?.length > 0 && (
            <Panel testId="connection-outgoing-card">
              <PanelHeading eyebrow="Sent" title="Requests you sent" />
              <ul className="space-y-3" data-testid="connection-outgoing-list">
                {connections.outgoing.map((entry) => (
                  <li key={entry.connection_id} className="flex items-center gap-4">
                    <AvatarOrb src={entry.citizen?.avatar_url} size="sm" />
                    <div className="min-w-0 flex-1">
                      <p className="mono text-xs text-gold-light">{entry.citizen?.alexander_id}</p>
                      <p className="text-[11px] text-slate-500">Pending · {formatRelative(entry.requested_at)}</p>
                    </div>
                    <button type="button" onClick={() => respond(entry.connection_id, "cancel")}
                      data-testid={`connection-cancel-${entry.connection_id}`}
                      className="mono rounded-full border border-white/10 px-4 py-2 text-[10px] uppercase tracking-[0.16em] text-slate-500 hover:text-slate-300">
                      Cancel
                    </button>
                  </li>
                ))}
              </ul>
            </Panel>
          )}

          <section>
            <p className="eyebrow mb-5">Your connections</p>
            {connections?.connections?.length ? (
              <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3"
                data-testid="connections-grid">
                {connections.connections.map((citizen) => (
                  <CitizenCard key={citizen.alexander_id} citizen={citizen} onChanged={load} />
                ))}
              </div>
            ) : (
              <EmptyState title="You have no connections yet."
                message="Open a citizen profile and send a connection request to begin."
                testId="connections-empty" />
            )}
          </section>
        </div>
      )}
    </div>
  );
}
