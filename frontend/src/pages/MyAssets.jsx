import { useCallback, useEffect, useState } from "react";
import { Panel } from "@/components/alexander/Panel";
import { AssetCard } from "@/components/alexander/AssetCard";
import { EmptyState, ErrorState, InlineLoader } from "@/components/alexander/States";
import { AlexBalance } from "@/components/alexander/AlexBalance";
import { ASSET_CATEGORY_FILTERS } from "@/constants/navigation";
import { api, apiMessage } from "@/lib/api";
import { formatAlex, formatAlexCompact } from "@/lib/format";
import { cn } from "@/lib/utils";

export default function MyAssets() {
  const [items, setItems] = useState([]);
  const [portfolio, setPortfolio] = useState(null);
  const [category, setCategory] = useState("ALL");
  const [city, setCity] = useState("ALL");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [{ data: assets }, { data: summary }] = await Promise.all([
        api.get("/assets/mine", { params: { category: category === "ALL" ? undefined : category } }),
        api.get("/assets/portfolio"),
      ]);
      setItems(assets.items);
      setPortfolio(summary);
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setLoading(false);
    }
  }, [category]);

  useEffect(() => { load(); }, [load]);

  const cities = [...new Set(items.map((a) => a.location?.city).filter(Boolean))].sort();
  const visible = city === "ALL" ? items : items.filter((a) => a.location?.city === city);

  return (
    <div data-testid="my-assets-page" className="space-y-8">
      <div>
        <p className="eyebrow mb-3">World holdings</p>
        <h1 className="display text-3xl text-slate-100 sm:text-4xl">Your Assets</h1>
      </div>

      {portfolio && (
        <Panel testId="portfolio-card">
          <div className="grid grid-cols-1 gap-8 sm:grid-cols-2 lg:grid-cols-4">
            <div>
              <p className="eyebrow mb-3">Portfolio value</p>
              <AlexBalance balance={portfolio.estimated_current_value} testId="portfolio-current-value" />
              <p className="mono mt-2 text-xs text-slate-500">
                {formatAlexCompact(portfolio.estimated_current_value)} ALEX
              </p>
            </div>
            <div>
              <p className="eyebrow mb-3">Total paid</p>
              <p className="mono text-lg text-slate-200" data-testid="portfolio-acquisition-value">
                {formatAlex(portfolio.total_acquisition_value)} ALEX
              </p>
            </div>
            <div>
              <p className="eyebrow mb-3">Holdings</p>
              <p className="mono text-lg text-slate-200" data-testid="portfolio-total-assets">
                {portfolio.total_assets}
              </p>
              <p className="mt-1 text-xs text-slate-500">{portfolio.assets_listed} listed for sale</p>
            </div>
            <div>
              <p className="eyebrow mb-3">By category</p>
              <ul className="space-y-1 text-xs text-slate-400" data-testid="portfolio-by-category">
                {Object.entries(portfolio.by_category).length === 0 && <li>None yet</li>}
                {Object.entries(portfolio.by_category).map(([key, count]) => (
                  <li key={key} className="mono uppercase tracking-[0.12em]">
                    {key.replace(/_/g, " ")} · {count}
                  </li>
                ))}
              </ul>
            </div>
          </div>
          <p className="mt-8 text-xs text-slate-600" data-testid="portfolio-disclaimer">
            {portfolio.disclaimer}
          </p>
        </Panel>
      )}

      <div className="flex flex-wrap gap-2" role="group" aria-label="Asset category filters">
        {ASSET_CATEGORY_FILTERS.map((option) => (
          <button key={option.value} type="button" data-testid={`my-assets-filter-${option.value}`}
            onClick={() => setCategory(option.value)} aria-pressed={category === option.value}
            className={cn(
              "mono rounded-full border px-4 py-1.5 text-[10px] uppercase tracking-[0.18em] transition-colors",
              category === option.value
                ? "border-gold/50 text-gold-light"
                : "border-white/10 text-slate-500 hover:border-gold/25 hover:text-slate-300"
            )}>
            {option.label}
          </button>
        ))}
      </div>

      {loading && <InlineLoader label="Gathering your holdings…" />}
      {!loading && error && <ErrorState message={error} onRetry={load} testId="my-assets-error" />}

      {!loading && !error && items.length === 0 && (
        <EmptyState title="No assets yet."
          message="Acquire your first holding in the Market to begin building your Alexander portfolio."
          testId="my-assets-empty" />
      )}

      {!loading && items.length > 0 && (
        <>
          {cities.length > 1 && (
            <div className="flex flex-wrap gap-2" role="group" aria-label="City filters">
              {["ALL", ...cities].map((option) => (
                <button key={option} type="button" data-testid={`my-assets-city-${option}`}
                  onClick={() => setCity(option)} aria-pressed={city === option}
                  className={cn(
                    "rounded-full border px-4 py-1.5 text-xs transition-colors",
                    city === option ? "border-gold/50 text-gold-light"
                      : "border-white/10 text-slate-500 hover:border-gold/25 hover:text-slate-300"
                  )}>
                  {option === "ALL" ? "All cities" : option}
                  {option !== "ALL" ? ` · ${items.filter((a) => a.location?.city === option).length}` : ""}
                </button>
              ))}
            </div>
          )}
          <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3" data-testid="my-assets-grid">
            {visible.map((asset) => <AssetCard key={asset.asset_id} asset={asset} />)}
          </div>
        </>
      )}
    </div>
  );
}
