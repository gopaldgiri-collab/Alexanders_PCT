import { useCallback, useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/select";
import { AssetCard } from "@/components/alexander/AssetCard";
import { EmptyState, ErrorState, InlineLoader } from "@/components/alexander/States";
import { Panel } from "@/components/alexander/Panel";
import { ASSET_CATEGORY_FILTERS, ASSET_SORTS } from "@/constants/navigation";
import { api, apiMessage } from "@/lib/api";

const digitsOnly = (value) => value.replace(/[^0-9]/g, "");

export default function Marketplace() {
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [category, setCategory] = useState("ALL");
  const [sort, setSort] = useState("NEWEST");
  const [minPrice, setMinPrice] = useState("");
  const [maxPrice, setMaxPrice] = useState("");
  const [applied, setApplied] = useState({ min: "", max: "" });

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const { data } = await api.get("/marketplace/listings", {
        params: {
          category, sort, page,
          min_price: applied.min || undefined,
          max_price: applied.max || undefined,
        },
      });
      setItems(data.items);
      setTotal(data.total);
      setHasMore(data.has_more);
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setLoading(false);
    }
  }, [category, sort, page, applied]);

  useEffect(() => { load(); }, [load]);

  return (
    <div data-testid="marketplace-page" className="space-y-8">
      <div>
        <p className="eyebrow mb-3">Global exchange</p>
        <h1 className="display text-3xl text-slate-100 sm:text-4xl">Market</h1>
        <p className="mt-3 max-w-2xl text-sm text-slate-400">
          Digital holdings across the Alexander world. Every resale must clear a 10% minimum increase
          over its last completed sale.
        </p>
      </div>

      <Panel testId="marketplace-filters" className="p-5 sm:p-6">
        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
          <div className="space-y-2">
            <Label className="text-xs uppercase tracking-[0.18em] text-slate-400">Category</Label>
            <Select value={category} onValueChange={(v) => { setPage(1); setCategory(v); }}>
              <SelectTrigger data-testid="filter-category-trigger" className="h-11 border-white/10 bg-white/[0.03] text-slate-200">
                <SelectValue />
              </SelectTrigger>
              <SelectContent className="border-white/10 bg-[rgba(15,15,20,0.97)]">
                {ASSET_CATEGORY_FILTERS.map((option) => (
                  <SelectItem key={option.value} value={option.value} data-testid={`filter-category-${option.value}`}>
                    {option.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <div className="space-y-2">
            <Label className="text-xs uppercase tracking-[0.18em] text-slate-400">Sort</Label>
            <Select value={sort} onValueChange={(v) => { setPage(1); setSort(v); }}>
              <SelectTrigger data-testid="filter-sort-trigger" className="h-11 border-white/10 bg-white/[0.03] text-slate-200">
                <SelectValue />
              </SelectTrigger>
              <SelectContent className="border-white/10 bg-[rgba(15,15,20,0.97)]">
                {ASSET_SORTS.map((option) => (
                  <SelectItem key={option.value} value={option.value} data-testid={`filter-sort-${option.value}`}>
                    {option.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <div className="space-y-2">
            <Label htmlFor="min-price" className="text-xs uppercase tracking-[0.18em] text-slate-400">Min price</Label>
            <Input id="min-price" inputMode="numeric" data-testid="filter-min-price" value={minPrice}
              onChange={(e) => setMinPrice(digitsOnly(e.target.value))}
              className="mono h-11 border-white/10 bg-white/[0.03] text-slate-100" />
          </div>

          <div className="space-y-2">
            <Label htmlFor="max-price" className="text-xs uppercase tracking-[0.18em] text-slate-400">Max price</Label>
            <div className="flex gap-2">
              <Input id="max-price" inputMode="numeric" data-testid="filter-max-price" value={maxPrice}
                onChange={(e) => setMaxPrice(digitsOnly(e.target.value))}
                className="mono h-11 border-white/10 bg-white/[0.03] text-slate-100" />
              <Button data-testid="filter-apply-button"
                onClick={() => { setPage(1); setApplied({ min: minPrice, max: maxPrice }); }}
                className="h-11 rounded-full bg-gold px-5 text-obsidian hover:bg-gold-light active:scale-95">
                Apply
              </Button>
            </div>
          </div>
        </div>
      </Panel>

      {loading && <InlineLoader label="Surveying the market…" />}
      {!loading && error && <ErrorState message={error} onRetry={load} testId="marketplace-error" />}

      {!loading && !error && items.length === 0 && (
        <EmptyState title="No assets listed yet."
          message="Listings appear here as citizens and Alexander offer holdings for sale."
          testId="marketplace-empty" />
      )}

      {!loading && items.length > 0 && (
        <>
          <p className="mono text-[11px] uppercase tracking-[0.18em] text-slate-500" data-testid="marketplace-result-count">
            {total} listing{total === 1 ? "" : "s"}
          </p>
          <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3" data-testid="marketplace-grid">
            {items.map((asset) => <AssetCard key={asset.asset_id} asset={asset} />)}
          </div>
          <div className="flex items-center gap-3">
            <Button variant="outline" disabled={page === 1} data-testid="marketplace-prev-page"
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="h-10 rounded-full border-white/15 bg-transparent text-slate-300">
              Previous
            </Button>
            <span className="mono text-xs text-slate-500" data-testid="marketplace-page-indicator">Page {page}</span>
            <Button variant="outline" disabled={!hasMore} data-testid="marketplace-next-page"
              onClick={() => setPage((p) => p + 1)}
              className="h-10 rounded-full border-white/15 bg-transparent text-slate-300">
              Next
            </Button>
          </div>
        </>
      )}
    </div>
  );
}
