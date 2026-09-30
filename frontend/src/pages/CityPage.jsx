import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Panel, PanelHeading } from "@/components/alexander/Panel";
import { Breadcrumbs } from "@/components/alexander/WorldCard";
import { AssetCard } from "@/components/alexander/AssetCard";
import { CitizenCard } from "@/components/alexander/CitizenCard";
import { BusinessCard } from "@/components/alexander/BusinessCards";
import { EmptyState, ErrorState, InlineLoader } from "@/components/alexander/States";
import { StatusBadge } from "@/components/alexander/StatusBadge";
import { Button } from "@/components/ui/button";
import { ASSET_CATEGORY_FILTERS } from "@/constants/navigation";
import { api, apiMessage } from "@/lib/api";
import { cn } from "@/lib/utils";
import { toast } from "sonner";
import { CitySocial } from "@/components/people/CitySocial";

export default function CityPage() {
  const { cityId } = useParams();
  const [city, setCity] = useState(null);
  const [current, setCurrent] = useState(null);
  const [citizens, setCitizens] = useState([]);
  const [businesses, setBusinesses] = useState(null);
  const [category, setCategory] = useState("ALL");
  const [loading, setLoading] = useState(true);
  const [travelling, setTravelling] = useState(false);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [{ data }, { data: world }] = await Promise.all([
        api.get(`/world/cities/${cityId}`, { params: { category: category === "ALL" ? undefined : category } }),
        api.get("/location/me"),
      ]);
      setCity(data);
      setCurrent(world.current_location);
      try {
        const { data: nearby } = await api.get("/citizens/nearby", { params: { city: cityId } });
        setCitizens(nearby.items || []);
      } catch {
        setCitizens([]);
      }
      try {
        // Phase 7 — businesses headquartered in this existing Alexander city.
        const { data: local } = await api.get(`/world/cities/${cityId}/businesses`);
        setBusinesses(local);
      } catch {
        setBusinesses(null);
      }
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setLoading(false);
    }
  }, [cityId, category]);

  useEffect(() => { load(); }, [load]);

  const travel = async () => {
    setTravelling(true);
    try {
      await api.post("/travel", { destination_city_id: city.id });
      toast.success(`Arrived in ${city.name}.`);
      await load();
    } catch (err) {
      toast.error(apiMessage(err));
    } finally {
      setTravelling(false);
    }
  };

  if (loading) return <InlineLoader label="Arriving at the city record…" />;
  if (error || !city) return <ErrorState message={error} onRetry={load} testId="city-error" />;

  const isHere = current?.city_id === city.id;

  return (
    <div data-testid="city-page" className="space-y-10">
      <Breadcrumbs trail={[
        { label: "World", to: "/world" },
        { label: city.country?.name, to: `/world/country/${city.country?.code}` },
        { label: city.name },
      ]} />
      <CitySocial cityId={cityId} />

      <section className="flex flex-wrap items-end justify-between gap-6">
        <div>
          <p className="eyebrow mb-3">{city.country?.name}</p>
          <h1 className="display text-3xl text-slate-100 sm:text-4xl" data-testid="city-name">{city.name}</h1>
          <p className="mt-3 max-w-2xl text-sm text-slate-400">{city.description}</p>
          <div className="mt-4 flex flex-wrap items-center gap-4">
            <StatusBadge status={city.status} testId="city-status-badge" />
            <span className="mono text-[10px] uppercase tracking-[0.16em] text-slate-500" data-testid="city-timezone">
              {city.timezone} · {city.timezone ? new Date().toLocaleTimeString(undefined, { timeZone: city.timezone, hour: "2-digit", minute: "2-digit" }) : ""}
            </span>
            <span className="mono text-[10px] uppercase tracking-[0.16em] text-slate-500" data-testid="city-citizens">
              {city.citizen_count} citizen{city.citizen_count === 1 ? "" : "s"} here
            </span>
          </div>
        </div>
        {isHere ? (
          <span className="mono rounded-full border border-gold/40 px-5 py-2.5 text-[10px] uppercase tracking-[0.18em] text-gold-light"
            data-testid="city-you-are-here">
            You are here
          </span>
        ) : (
          <Button onClick={travel} disabled={travelling} data-testid="city-travel-button"
            className="h-11 rounded-full bg-gold px-7 text-obsidian hover:bg-gold-light active:scale-95">
            {travelling ? "Travelling…" : `Travel to ${city.name}`}
          </Button>
        )}
      </section>

      {businesses && (businesses.items || []).length > 0 && (
        <Panel testId="city-businesses-card">
          <PanelHeading eyebrow="Enterprise" title="Businesses in this city"
            description={`${businesses.total} headquartered here · ${businesses.hiring} hiring now`} />
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {businesses.items.map((business) => (
              <BusinessCard key={business.business_id} business={business}
                to={`/business/${business.business_id}`} />
            ))}
          </div>
        </Panel>
      )}

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-3">
        <Panel testId="city-districts-card">
          <PanelHeading eyebrow="Areas" title="Districts" />
          {city.districts?.length ? (
            <ul className="space-y-3" data-testid="city-districts-list">
              {city.districts.map((d) => (
                <li key={d.id}>
                  <a href={`/world/district/${d.code}`} data-testid={`district-link-${d.code}`}
                    className="mono text-xs uppercase tracking-[0.14em] text-slate-400 hover:text-gold-light">
                    {d.name}
                  </a>
                </li>
              ))}
            </ul>
          ) : <EmptyState title="No districts mapped yet." testId="city-districts-empty" />}
        </Panel>

        <Panel testId="city-places-card">
          <PanelHeading eyebrow="Locations" title="Places" />
          {city.places?.length ? (
            <ul className="space-y-3" data-testid="city-places-list">
              {city.places.map((p) => (
                <li key={p.id} className="flex items-center justify-between gap-3">
                  <a href={`/world/place/${p.code}`} data-testid={`place-link-${p.code}`}
                    className="text-sm text-slate-300 hover:text-gold-light">{p.name}</a>
                  <span className="mono text-[10px] uppercase tracking-[0.14em] text-slate-600">
                    {String(p.place_type || "").replace(/_/g, " ")}
                  </span>
                </li>
              ))}
            </ul>
          ) : <EmptyState title="No places yet." testId="city-places-empty" />}
        </Panel>

        <Panel testId="city-buildings-card">
          <PanelHeading eyebrow="Structures" title="Buildings" />
          {city.buildings?.length ? (
            <ul className="space-y-3" data-testid="city-buildings-list">
              {city.buildings.map((b) => (
                <li key={b.id}>
                  <a href={`/world/building/${b.code}`} data-testid={`building-link-${b.code}`}
                    className="text-sm text-slate-300 hover:text-gold-light">{b.name}</a>
                </li>
              ))}
            </ul>
          ) : <EmptyState title="No buildings yet." testId="city-buildings-empty" />}
        </Panel>
      </div>

      <section>
        <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
          <p className="eyebrow">People here</p>
          <Link to={`/citizens?tab=directory`} data-testid="city-citizens-directory-link"
            className="mono text-[10px] uppercase tracking-[0.16em] text-slate-500 hover:text-gold-light">
            Discover people
          </Link>
        </div>
        {citizens.length ? (
          <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3"
            data-testid="city-citizens-grid">
            {citizens.map((citizen) => (
              <CitizenCard key={citizen.alexander_id} citizen={citizen} onChanged={load} compact />
            ))}
          </div>
        ) : (
          <EmptyState title={`No one is publicly visible in ${city.name} right now.`}
            message="Citizens choose whether their location appears to others."
            testId="city-citizens-empty" />
        )}
      </section>

      <section>
        <p className="eyebrow mb-5">Assets in {city.name}</p>
        <div className="mb-6 flex flex-wrap gap-2">
          {ASSET_CATEGORY_FILTERS.map((option) => (
            <button key={option.value} type="button" data-testid={`city-filter-${option.value}`}
              onClick={() => setCategory(option.value)} aria-pressed={category === option.value}
              className={cn(
                "mono rounded-full border px-4 py-1.5 text-[10px] uppercase tracking-[0.18em] transition-colors",
                category === option.value ? "border-gold/50 text-gold-light"
                  : "border-white/10 text-slate-500 hover:border-gold/25 hover:text-slate-300"
              )}>
              {option.label}
            </button>
          ))}
        </div>
        {city.assets?.length ? (
          <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3" data-testid="city-assets-grid">
            {city.assets.map((asset) => <AssetCard key={asset.asset_id} asset={asset} />)}
          </div>
        ) : (
          <EmptyState title={`No assets are currently available in ${city.name}.`}
            message="Explore another city in the world directory."
            testId="city-assets-empty" />
        )}
      </section>

      <p className="text-xs text-slate-600" data-testid="city-disclaimer">{city.disclaimer}</p>
    </div>
  );
}
