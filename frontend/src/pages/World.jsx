import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Panel } from "@/components/alexander/Panel";
import { WorldCard } from "@/components/alexander/WorldCard";
import { AssetCard } from "@/components/alexander/AssetCard";
import { AlexBalance } from "@/components/alexander/AlexBalance";
import { EmptyState, ErrorState, InlineLoader } from "@/components/alexander/States";
import { Button } from "@/components/ui/button";
import { api, apiMessage } from "@/lib/api";
import { SocialWorld } from "@/components/people/SocialWorld";

export default function World() {
  const [explore, setExplore] = useState(null);
  const [world, setWorld] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const [{ data: exploreData }, { data: worldData }] = await Promise.all([
        api.get("/world/explore"),
        api.get("/location/me"),
      ]);
      setExplore(exploreData);
      setWorld(worldData);
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  if (loading) return <InlineLoader label="Opening the world…" />;
  if (error) return <ErrorState message={error} onRetry={load} testId="world-error" />;

  return (
    <div data-testid="world-page" className="space-y-12">
      <SocialWorld />
      <section>
        <p className="eyebrow mb-4">Places, properties & businesses</p>
        <h1 className="display text-4xl text-slate-100 sm:text-5xl">Explore the places behind the people.</h1>
        <p className="mt-4 max-w-2xl text-sm leading-relaxed text-slate-400">
          Countries, cities, districts and places across the Alexander world. Travel freely — your
          holdings stay exactly where they are.
        </p>
      </section>

      <Panel testId="my-world-strip">
        <div className="grid grid-cols-1 gap-8 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <p className="eyebrow mb-3">Currently in</p>
            <p className="display text-lg text-slate-100" data-testid="world-current-location">
              {world?.current_location?.city || "—"}
            </p>
            <p className="mt-1 text-xs text-slate-500">{world?.current_location?.country || ""}</p>
          </div>
          <div>
            <p className="eyebrow mb-3">Home</p>
            <p className="display text-lg text-slate-100" data-testid="world-home">
              {world?.home?.name || "Not set"}
            </p>
            <p className="mt-1 text-xs text-slate-500">
              {world?.home ? `${world.home.city}, ${world.home.country}` : "Choose a residence you own"}
            </p>
          </div>
          <div>
            <p className="eyebrow mb-3">Places visited</p>
            <p className="display text-lg text-slate-100" data-testid="world-visited">
              {world?.cities_visited ?? 0} cities · {world?.countries_visited ?? 0} countries
            </p>
          </div>
          <div>
            <p className="eyebrow mb-3">Digital wealth</p>
            <AlexBalance balance={world?.portfolio?.estimated_current_value} size="sm" testId="world-portfolio-value" />
            <p className="mt-1 text-xs text-slate-500">
              {world?.portfolio?.total_assets ?? 0} digital asset{world?.portfolio?.total_assets === 1 ? "" : "s"}
            </p>
          </div>
        </div>
        <div className="mt-8 flex flex-wrap gap-3">
          <Button asChild data-testid="world-my-home-button"
            className="h-11 rounded-full bg-gold px-6 text-obsidian hover:bg-gold-light active:scale-95">
            <Link to="/my-home">My Home</Link>
          </Button>
          <Button asChild variant="outline" data-testid="world-market-button"
            className="h-11 rounded-full border-white/15 bg-transparent px-6 text-slate-300 hover:border-gold/40 hover:text-gold-light">
            <Link to="/market">Market</Link>
          </Button>
        </div>
      </Panel>

      <section>
        <p className="eyebrow mb-6">Countries</p>
        {explore?.countries?.length ? (
          <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4" data-testid="world-countries-grid">
            {explore.countries.map((country) => (
              <WorldCard key={country.id} to={`/world/country/${country.code}`}
                testId={`country-card-${country.country_code}`}
                title={country.name} subtitle={country.metadata?.continent}
                image={country.media?.hero}
                meta={`${country.city_count} cities · ${country.asset_count} assets`} />
            ))}
          </div>
        ) : (
          <EmptyState title="No countries are open yet." testId="world-countries-empty" />
        )}
      </section>

      <section>
        <p className="eyebrow mb-6">Featured cities</p>
        <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4" data-testid="world-cities-grid">
          {explore?.featured_cities?.map((city) => (
            <WorldCard key={city.id} to={`/world/city/${city.code}`}
              testId={`city-card-${city.city_code}`}
              title={city.name} subtitle={city.country_name} image={city.media?.hero}
              meta={`${city.listing_count} listed · ${city.asset_count} assets`} />
          ))}
        </div>
      </section>

      <section>
        <div className="mb-6 flex items-end justify-between">
          <p className="eyebrow">Notable assets</p>
          <Link to="/market" className="text-xs uppercase tracking-[0.18em] text-slate-500 hover:text-gold-light">
            All listings
          </Link>
        </div>
        <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3" data-testid="world-assets-grid">
          {explore?.featured_assets?.map((asset) => <AssetCard key={asset.asset_id} asset={asset} />)}
        </div>
      </section>

      <p className="text-xs leading-relaxed text-slate-600" data-testid="world-disclaimer">
        {explore?.disclaimer}
      </p>
    </div>
  );
}
