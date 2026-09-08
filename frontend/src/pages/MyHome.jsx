import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Home as HomeIcon } from "lucide-react";
import { Panel, PanelHeading, FieldRow } from "@/components/alexander/Panel";
import { EmptyState, ErrorState, InlineLoader } from "@/components/alexander/States";
import { StatusBadge } from "@/components/alexander/StatusBadge";
import { AlexBalance } from "@/components/alexander/AlexBalance";
import { Button } from "@/components/ui/button";
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/select";
import { api, apiMessage } from "@/lib/api";
import { formatAlex, formatDateTime } from "@/lib/format";
import { toast } from "sonner";

const RESIDENTIAL = ["APARTMENT", "PENTHOUSE", "VILLA", "HOUSE"];

export default function MyHome() {
  const [world, setWorld] = useState(null);
  const [candidates, setCandidates] = useState([]);
  const [selected, setSelected] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [{ data: worldData }, { data: assets }] = await Promise.all([
        api.get("/location/me"),
        api.get("/assets/mine"),
      ]);
      setWorld(worldData);
      const residential = assets.items.filter(
        (a) => a.category === "PROPERTY" && RESIDENTIAL.includes(a.asset_type)
      );
      setCandidates(residential);
      setSelected(residential[0]?.asset_id || "");
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const setHome = async () => {
    setBusy(true);
    try {
      await api.put("/home", { asset_id: selected });
      toast.success("Home assigned.");
      await load();
    } catch (err) {
      toast.error(apiMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const removeHome = async () => {
    setBusy(true);
    try {
      await api.delete("/home");
      toast.success("Home designation removed. Your property is untouched.");
      await load();
    } catch (err) {
      toast.error(apiMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const setVisibility = async (value) => {
    try {
      const { data } = await api.put("/location/visibility", { location_visibility: value });
      setWorld(data);
      toast.success("Location privacy updated.");
    } catch (err) {
      toast.error(apiMessage(err));
    }
  };

  if (loading) return <InlineLoader label="Opening your digital life…" />;
  if (error) return <ErrorState message={error} onRetry={load} testId="my-home-error" />;

  const home = world?.home;

  return (
    <div data-testid="my-home-page" className="space-y-8">
      <div>
        <p className="eyebrow mb-3">Digital life</p>
        <h1 className="display text-3xl text-slate-100 sm:text-4xl">My World</h1>
      </div>

      <Panel testId="my-world-summary">
        <div className="grid grid-cols-1 gap-8 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <p className="eyebrow mb-3">Currently in</p>
            <p className="display text-lg text-slate-100" data-testid="summary-current-city">
              {world?.current_location?.city || "—"}
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Arrived {formatDateTime(world?.current_location?.arrived_at)}
            </p>
          </div>
          <div>
            <p className="eyebrow mb-3">Presence</p>
            <StatusBadge status={world?.presence} testId="summary-presence" />
          </div>
          <div>
            <p className="eyebrow mb-3">Visited</p>
            <p className="display text-lg text-slate-100" data-testid="summary-visited">
              {world?.cities_visited ?? 0} cities · {world?.countries_visited ?? 0} countries
            </p>
          </div>
          <div>
            <p className="eyebrow mb-3">Portfolio</p>
            <AlexBalance balance={world?.portfolio?.estimated_current_value} size="sm" testId="summary-portfolio" />
            <p className="mt-1 text-xs text-slate-500">Digital-world holdings</p>
          </div>
        </div>
      </Panel>

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-2">
        <Panel testId="home-card">
          <PanelHeading eyebrow="Residence" title="My Home"
            description="Your home is a residence you own. Removing it never sells or transfers the property." />
          {home ? (
            <>
              <div className="mb-6 flex items-center gap-4">
                <span className="grid h-12 w-12 place-items-center rounded-full border border-gold/30 text-gold-light">
                  <HomeIcon className="h-5 w-5" />
                </span>
                <div>
                  <p className="display text-lg text-slate-100" data-testid="home-name">{home.name}</p>
                  <p className="text-xs text-slate-500">{home.city}, {home.country}</p>
                </div>
              </div>
              <dl>
                <FieldRow label="Asset ID" mono value={home.asset_code} testId="home-asset-code" />
                <FieldRow label="Type" value={String(home.asset_type || "").replace(/_/g, " ")} testId="home-type" />
                <FieldRow label="Value" mono value={`${formatAlex(home.current_value)} ALEX`} testId="home-value" />
                <FieldRow label="Occupancy" value={String(home.occupancy || "").replace(/_/g, " ")} testId="home-occupancy" />
                <FieldRow label="Set" value={formatDateTime(home.set_at)} testId="home-set-at" />
              </dl>
              <div className="mt-6 flex flex-wrap gap-3">
                <Button asChild data-testid="home-view-button"
                  className="h-11 rounded-full bg-gold px-6 text-obsidian hover:bg-gold-light">
                  <Link to={`/market/asset/${home.asset_id}`}>View home</Link>
                </Button>
                <Button onClick={removeHome} disabled={busy} variant="outline" data-testid="home-remove-button"
                  className="h-11 rounded-full border-white/15 bg-transparent px-6 text-slate-300 hover:border-gold/40">
                  Remove home
                </Button>
              </div>
            </>
          ) : candidates.length ? (
            <div className="space-y-5" data-testid="home-select-block">
              <p className="text-sm text-slate-400">Choose one of your residences as your Alexander home.</p>
              <Select value={selected} onValueChange={setSelected}>
                <SelectTrigger data-testid="home-select-trigger" className="h-11 border-white/10 bg-white/[0.03] text-slate-200">
                  <SelectValue placeholder="Select a residence" />
                </SelectTrigger>
                <SelectContent className="border-white/10 bg-[rgba(15,15,20,0.97)]">
                  {candidates.map((asset) => (
                    <SelectItem key={asset.asset_id} value={asset.asset_id} data-testid={`home-option-${asset.asset_code}`}>
                      {asset.name} · {asset.location?.city}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <Button onClick={setHome} disabled={busy || !selected} data-testid="home-set-button"
                className="h-11 rounded-full bg-gold px-6 text-obsidian hover:bg-gold-light active:scale-95">
                {busy ? "Assigning…" : "Make this my home"}
              </Button>
            </div>
          ) : (
            <EmptyState title="No home yet."
              message="Acquire an apartment, penthouse, villa or house in the Market to establish your home."
              testId="home-empty" />
          )}
        </Panel>

        <div className="space-y-8">
          <Panel testId="travel-card">
            <PanelHeading eyebrow="Journeys" title="Recent travel" />
            {world?.recent_travel?.length ? (
              <ul className="divide-y divide-white/5" data-testid="travel-list">
                {world.recent_travel.map((t) => (
                  <li key={t.travel_id} className="flex items-center justify-between gap-4 py-3">
                    <span className="text-sm text-slate-300">
                      {t.origin || "—"} → {t.destination}
                    </span>
                    <span className="mono text-[10px] uppercase tracking-[0.16em] text-slate-500">
                      {t.status} · {formatDateTime(t.arrived_at || t.departed_at)}
                    </span>
                  </li>
                ))}
              </ul>
            ) : (
              <EmptyState title="No journeys yet."
                message="Travel from any city page in the world directory."
                testId="travel-empty" />
            )}
            <Button asChild variant="outline" data-testid="travel-explore-button"
              className="mt-6 h-10 rounded-full border-white/15 bg-transparent text-slate-300 hover:border-gold/40 hover:text-gold-light">
              <Link to="/world">Explore the world</Link>
            </Button>
          </Panel>

          <Panel testId="visited-card">
            <PanelHeading eyebrow="History" title="Places I've visited" />
            {world?.visits?.length ? (
              <ul className="flex flex-wrap gap-2" data-testid="visited-list">
                {world.visits.map((v) => (
                  <li key={v.city_id}
                    className="mono rounded-full border border-white/10 px-4 py-1.5 text-[10px] uppercase tracking-[0.16em] text-slate-400">
                    {v.city} · {v.visit_count}
                  </li>
                ))}
              </ul>
            ) : <EmptyState title="No visits recorded yet." testId="visited-empty" />}
          </Panel>

          <Panel testId="location-privacy-card">
            <PanelHeading eyebrow="Privacy" title="Location visibility"
              description="Private by default. Your Alexander ID stays public either way." />
            <Select value={world?.location_visibility} onValueChange={setVisibility}>
              <SelectTrigger data-testid="location-visibility-trigger" className="h-11 border-white/10 bg-white/[0.03] text-slate-200">
                <SelectValue />
              </SelectTrigger>
              <SelectContent className="border-white/10 bg-[rgba(15,15,20,0.97)]">
                <SelectItem value="PRIVATE" data-testid="visibility-private">Private</SelectItem>
                <SelectItem value="FRIENDS_ONLY" data-testid="visibility-friends">Friends only (later phase)</SelectItem>
                <SelectItem value="PUBLIC" data-testid="visibility-public">Public</SelectItem>
              </SelectContent>
            </Select>
          </Panel>
        </div>
      </div>

      <p className="text-xs text-slate-600" data-testid="my-home-disclaimer">{world?.disclaimer}</p>
    </div>
  );
}
