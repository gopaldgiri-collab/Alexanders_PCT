import React, { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Building2, Search } from "lucide-react";
import { Panel, PanelHeading } from "@/components/alexander/Panel";
import { EmptyState, ErrorState, InlineLoader } from "@/components/alexander/States";
import { GoldButton, QuietButton, SectionHeading } from "@/components/alexander/WorkCards";
import { BusinessCard } from "@/components/alexander/BusinessCards";
import { Input } from "@/components/ui/input";
import { api, apiMessage } from "@/lib/api";
import { cn } from "@/lib/utils";

const SORTS = [
  { value: "TRENDING", label: "Trending" },
  { value: "REPUTATION", label: "Reputation" },
  { value: "LEVEL", label: "Level" },
  { value: "HIRING", label: "Hiring" },
  { value: "NEWEST", label: "Newest" },
];

export default function Business() {
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const [config, setConfig] = useState(null);
  const [sections, setSections] = useState(null);
  const [results, setResults] = useState(null);
  const [query, setQuery] = useState(params.get("q") || "");
  const [category, setCategory] = useState(params.get("category") || "ALL");
  const [sort, setSort] = useState("TRENDING");
  const [hiring, setHiring] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const searching = Boolean(query || category !== "ALL" || hiring || sort !== "TRENDING");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [{ data: cfg }, rails] = await Promise.all([
        api.get("/businesses/config"),
        searching ? Promise.resolve(null) : api.get("/businesses/sections"),
      ]);
      setConfig(cfg);
      if (rails) setSections(rails.data);
      if (searching) {
        const { data } = await api.get("/businesses", {
          params: {
            q: query || undefined,
            category: category === "ALL" ? undefined : category,
            hiring: hiring || undefined,
            sort,
            page_size: 24,
          },
        });
        setResults(data);
      }
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setLoading(false);
    }
  }, [query, category, hiring, sort, searching]);

  useEffect(() => { load(); }, [load]);

  const submit = (event) => {
    event.preventDefault();
    const next = new URLSearchParams(params);
    if (query) next.set("q", query); else next.delete("q");
    setParams(next, { replace: true });
    load();
  };

  if (loading && !config) return <InlineLoader label="Opening the business directory…" />;
  if (error && !config) return <ErrorState message={error} onRetry={load} />;

  return (
    <div className="space-y-6" data-testid="business-directory">
      <Panel>
        <PanelHeading
          eyebrow="Digital Business"
          title="Alexander Business Directory"
          description="Fictional digital organizations founded by citizens — hiring, creating and growing inside the Alexander world."
          action={(
            <div className="flex flex-wrap gap-2">
              <QuietButton onClick={() => navigate("/business/mine")} data-testid="nav-my-businesses">
                My businesses
              </QuietButton>
              <GoldButton onClick={() => navigate("/business/new")} data-testid="nav-create-business">
                Found a business
              </GoldButton>
            </div>
          )}
        />

        <form onSubmit={submit} className="flex flex-col gap-3 sm:flex-row">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
            <Input value={query} onChange={(e) => setQuery(e.target.value)}
              placeholder="Search businesses by name or code" className="pl-9"
              data-testid="business-search-input" />
          </div>
          <GoldButton type="submit" data-testid="business-search-submit">Search</GoldButton>
        </form>

        <div className="mt-4 flex flex-wrap items-center gap-2">
          <button type="button" onClick={() => setCategory("ALL")}
            className={cn("mono rounded-full border px-3 py-1.5 text-[10px] uppercase tracking-[0.14em] transition-colors",
              category === "ALL" ? "border-gold/50 text-gold-deep" : "border-white/[0.10] text-slate-400 hover:border-gold/30")}>
            All industries
          </button>
          {(config?.categories || []).slice(0, 10).map((item) => (
            <button key={item.category} type="button" onClick={() => setCategory(item.category)}
              className={cn("mono rounded-full border px-3 py-1.5 text-[10px] uppercase tracking-[0.14em] transition-colors",
                category === item.category ? "border-gold/50 text-gold-deep" : "border-white/[0.10] text-slate-400 hover:border-gold/30")}>
              {item.label}
            </button>
          ))}
        </div>

        <div className="mt-3 flex flex-wrap items-center gap-2">
          {SORTS.map((option) => (
            <button key={option.value} type="button" onClick={() => setSort(option.value)}
              className={cn("mono rounded-full px-3 py-1 text-[10px] uppercase tracking-[0.14em] transition-colors",
                sort === option.value ? "text-gold-deep" : "text-slate-500 hover:text-gold-light")}>
              {option.label}
            </button>
          ))}
          <button type="button" onClick={() => setHiring((value) => !value)}
            className={cn("mono rounded-full border px-3 py-1 text-[10px] uppercase tracking-[0.14em] transition-colors",
              hiring ? "border-gold/50 text-gold-deep" : "border-white/[0.10] text-slate-400")}
            data-testid="filter-hiring">
            Hiring now
          </button>
        </div>
      </Panel>

      {loading && <InlineLoader label="Loading businesses…" />}

      {!loading && searching && (
        <Panel>
          <SectionHeading eyebrow={`${results?.total ?? 0} found`} title="Search results" />
          {(results?.items || []).length === 0 ? (
            <EmptyState title="No businesses match" icon={Building2}
              message="Try another industry, or found the business Alexander is missing." />
          ) : (
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
              {results.items.map((business) => (
                <BusinessCard key={business.business_id} business={business}
                  to={`/business/${business.business_id}`}
                  testId={`business-card-${business.business_code}`} />
              ))}
            </div>
          )}
        </Panel>
      )}

      {!loading && !searching && sections && (
        <div className="space-y-6">
          {[
            { key: "hiring", eyebrow: "Opportunity", title: "Businesses hiring now" },
            { key: "notable", eyebrow: "Standing", title: "Notable enterprises" },
            { key: "with_products", eyebrow: "Creation", title: "Businesses with products" },
            { key: "new", eyebrow: "New", title: "Recently founded" },
          ].map((rail) => (
            (sections[rail.key] || []).length > 0 && (
              <Panel key={rail.key}>
                <SectionHeading eyebrow={rail.eyebrow} title={rail.title} />
                <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
                  {sections[rail.key].map((business) => (
                    <BusinessCard key={business.business_id} business={business}
                      to={`/business/${business.business_id}`} />
                  ))}
                </div>
              </Panel>
            )
          ))}
          {Object.values(sections).every((rail) => (rail || []).length === 0) && (
            <Panel>
              <EmptyState title="Alexander is waiting for its first business" icon={Building2}
                message="No business has been founded yet. Yours could be the first." />
              <div className="mt-4 text-center">
                <Link to="/business/new"
                  className="mono inline-flex items-center rounded-full bg-gold px-6 py-3 text-[11px] font-semibold uppercase tracking-[0.16em] text-obsidian transition-all hover:bg-gold-muted">
                  Found the first business
                </Link>
              </div>
            </Panel>
          )}
        </div>
      )}

      <p className="px-2 text-[11px] text-slate-500">{config?.disclaimer}</p>
    </div>
  );
}
