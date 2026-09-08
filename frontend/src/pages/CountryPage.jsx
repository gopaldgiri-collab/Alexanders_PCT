import { useCallback, useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { Breadcrumbs, WorldCard } from "@/components/alexander/WorldCard";
import { AssetCard } from "@/components/alexander/AssetCard";
import { EmptyState, ErrorState, InlineLoader } from "@/components/alexander/States";
import { api, apiMessage } from "@/lib/api";

export default function CountryPage() {
  const { countryId } = useParams();
  const [country, setCountry] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const { data } = await api.get(`/world/countries/${countryId}`);
      setCountry(data);
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setLoading(false);
    }
  }, [countryId]);

  useEffect(() => { load(); }, [load]);

  if (loading) return <InlineLoader label="Opening the country record…" />;
  if (error || !country) return <ErrorState message={error} onRetry={load} testId="country-error" />;

  return (
    <div data-testid="country-page" className="space-y-10">
      <Breadcrumbs trail={[{ label: "Alexander", to: "/world" }, { label: country.name }]} />

      <section>
        <p className="eyebrow mb-3">{country.metadata?.continent}</p>
        <h1 className="display text-3xl text-slate-100 sm:text-4xl" data-testid="country-name">{country.name}</h1>
        <p className="mt-3 max-w-2xl text-sm text-slate-400">{country.description}</p>
      </section>

      <section>
        <p className="eyebrow mb-6">Cities</p>
        {country.cities?.length ? (
          <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4" data-testid="country-cities-grid">
            {country.cities.map((city) => (
              <WorldCard key={city.id} to={`/world/city/${city.code}`}
                testId={`country-city-card-${city.city_code}`}
                title={city.name} subtitle={city.timezone}
                meta={`${city.listing_count} listed · ${city.asset_count} assets`} />
            ))}
          </div>
        ) : <EmptyState title="No cities are open here yet." testId="country-cities-empty" />}
      </section>

      <section>
        <p className="eyebrow mb-6">Available in {country.name}</p>
        {country.assets?.length ? (
          <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3" data-testid="country-assets-grid">
            {country.assets.map((asset) => <AssetCard key={asset.asset_id} asset={asset} />)}
          </div>
        ) : (
          <EmptyState title={`No assets are currently listed in ${country.name}.`}
            testId="country-assets-empty" />
        )}
      </section>

      <p className="text-xs text-slate-600">{country.disclaimer}</p>
    </div>
  );
}
