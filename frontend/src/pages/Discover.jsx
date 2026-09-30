import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Heart, SlidersHorizontal, X } from "lucide-react";
import { api, apiMessage } from "@/lib/api";
import { ErrorState, InlineLoader } from "@/components/alexander/States";
import { ChipPicker, ModeTiles, PeopleGrid, SectionTitle } from "@/components/people/PeopleUI";
import { LOOKING_FOR } from "@/constants/people";
import { cn } from "@/lib/utils";

const SECTIONS = [
  { key: "recommended", title: "Recommended for you", subtitle: "Shared interests, intentions and lifestyle." },
  { key: "new_people", title: "New people", subtitle: "Recently active on Alexanders.life." },
  { key: "nearby", title: "Nearby · same city", subtitle: "City-level only — precise location is never shared." },
  { key: "similar_interests", title: "Similar interests", subtitle: "People who love what you love." },
  { key: "people_you_may_know", title: "People you may know", subtitle: "Through mutual connections." },
];

const MODE_COPY = {
  ALL: "Everyone you might click with — for dating, friendship, networking or activities.",
  DATE: "People who opted in to dating, are 18+ and fit each other's preferences.",
  CONNECT: "Friends, networking and activity partners — no dating required.",
  DISCOVER: "Broader discovery: new people, your city and people with your interests.",
};
const CONNECT_INTENTS = [
  { value: "FRIENDSHIP", label: "🤝 Friendship" },
  { value: "NETWORKING", label: "💼 Networking" },
  { value: "ACTIVITIES", label: "🎯 Activity partners" },
  { value: "MEETING_PEOPLE", label: "🌎 Meeting people" },
];

const input = "w-full rounded-xl border border-[#1a1509]/10 bg-[#ffffff] px-3 py-2 text-sm text-slate-100 outline-none focus:border-gold/60";
const EMPTY_FILTERS = { looking_for: [], age_min: "", age_max: "", location: "", distance: "ANYWHERE", interests: [],
  lifestyle: [], intent: "", languages: [], travel: "", career: "", education: "", q: "" };

export default function Discover() {
  const [params, setParams] = useSearchParams();
  const mode = (params.get("mode") || "ALL").toUpperCase();
  const forParam = params.get("for") || "";
  const fromFor = useRef(false);
  const [options, setOptions] = useState(null);
  const [sections, setSections] = useState(null);
  const [results, setResults] = useState(null);
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [applied, setApplied] = useState(null);
  const [showFilters, setShowFilters] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => { api.get("/people/options").then(({ data }) => setOptions(data)).catch(() => {}); }, []);

  const loadSections = useCallback(async () => {
    setError("");
    setSections(null);
    try {
      const { data } = await api.get("/discover", { params: { mode } });
      setSections(data);
    } catch (err) { setError(apiMessage(err)); }
  }, [mode]);

  const search = useCallback(async (f, page = 1) => {
    setError("");
    const query = { mode, page };
    Object.entries(f).forEach(([k, v]) => {
      if (Array.isArray(v) ? v.length : v && v !== "ANYWHERE") query[k] = Array.isArray(v) ? v.join(",") : v;
    });
    try {
      const { data } = await api.get("/discover/people", { params: query });
      setResults((prev) => (page > 1 && prev ? { ...data, items: [...prev.items, ...data.items] } : data));
    } catch (err) { setError(apiMessage(err)); }
  }, [mode]);

  useEffect(() => {
    // Friendship / networking / activities are first-class — one tap, no dating needed.
    if (forParam) { fromFor.current = true; setResults(null); setApplied({ ...EMPTY_FILTERS, looking_for: [forParam] }); }
    else if (fromFor.current) { fromFor.current = false; setApplied(null); setResults(null); }
  }, [forParam]);

  useEffect(() => {
    if (applied) search(applied); else loadSections();
  }, [mode, applied, search, loadSections]);

  const activeCount = useMemo(() => applied ? Object.entries(applied).filter(([, v]) => (Array.isArray(v) ? v.length : v && v !== "ANYWHERE")).length : 0, [applied]);
  const setMode = (m) => setParams(m === "ALL" ? {} : { mode: m });
  const setFor = (v) => setParams(v ? { mode: "CONNECT", for: v } : { mode: "CONNECT" });
  const set = (k) => (v) => setFilters((f) => ({ ...f, [k]: v?.target ? v.target.value : v }));
  const allInterests = options?.interest_groups?.flatMap((g) => g.items) || [];
  const datingGate = mode === "DATE" && (sections || results) && !(sections || results).viewer_dating_enabled;

  return (
    <div data-testid="discover-page" className="space-y-10">
      <header className="space-y-5">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="eyebrow">Discover</p>
            <h1 className="display mt-2 text-3xl text-slate-100 sm:text-4xl">Discover People</h1>
            <p className="mt-2 max-w-xl text-slate-400">Find people who match your interests, lifestyle and intentions.</p>
          </div>
          <button type="button" onClick={() => setShowFilters((v) => !v)} data-testid="discover-filters-toggle"
            className="inline-flex items-center gap-2 rounded-full border border-[#1a1509]/10 bg-[#ffffff] px-4 py-2.5 text-sm font-semibold text-slate-200 hover:border-gold/50">
            <SlidersHorizontal className="h-4 w-4" /> Filters{activeCount ? ` · ${activeCount}` : ""}
          </button>
        </div>
        <ModeTiles active={mode} onSelect={(m) => setMode(mode === m ? "ALL" : m)} compact />
        <p data-testid="discover-mode-copy" className="text-sm text-slate-500">{MODE_COPY[mode] || MODE_COPY.ALL}</p>
        {mode === "CONNECT" && (
          <div className="flex flex-wrap gap-2" data-testid="connect-intents">
            {CONNECT_INTENTS.map((o) => (
              <button key={o.value} type="button" onClick={() => setFor(forParam === o.value ? "" : o.value)}
                data-testid={`connect-intent-${o.value.toLowerCase()}`}
                className={cn("rounded-full border px-4 py-2 text-[13px] font-medium transition",
                  forParam === o.value ? "border-gold bg-gold/[0.14] text-gold-deep" : "border-[#1a1509]/10 bg-[#ffffff] text-slate-300 hover:border-gold/40")}>
                {o.label}
              </button>
            ))}
          </div>
        )}
      </header>

      {showFilters && options && (
        <section data-testid="discover-filters" className="space-y-5 rounded-3xl border border-[#1a1509]/[0.07] bg-[#ffffff] p-5 sm:p-6">
          <div>
            <p className="eyebrow mb-2">Looking for</p>
            <ChipPicker testId="filter-looking-for" options={LOOKING_FOR} value={filters.looking_for} onChange={set("looking_for")} />
          </div>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <label className="text-[12px] text-slate-500">Age from<input type="number" min={18} max={100} className={input} value={filters.age_min} onChange={set("age_min")} data-testid="filter-age-min" /></label>
            <label className="text-[12px] text-slate-500">Age to<input type="number" min={18} max={100} className={input} value={filters.age_max} onChange={set("age_max")} data-testid="filter-age-max" /></label>
            <label className="text-[12px] text-slate-500">Location<input className={input} placeholder="City or country" value={filters.location} onChange={set("location")} data-testid="filter-location" /></label>
            <label className="text-[12px] text-slate-500">Distance
              <select className={input} value={filters.distance} onChange={set("distance")} data-testid="filter-distance">
                <option value="ANYWHERE">Anywhere</option><option value="SAME_COUNTRY">My country</option><option value="SAME_CITY">My city</option>
              </select>
            </label>
            <label className="text-[12px] text-slate-500">Relationship intent
              <select className={input} value={filters.intent} onChange={set("intent")} data-testid="filter-intent">
                <option value="">Any</option>
                {options.dating_intents.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
              </select>
            </label>
            <label className="text-[12px] text-slate-500">Travel<input className={input} placeholder="e.g. Japan" value={filters.travel} onChange={set("travel")} data-testid="filter-travel" /></label>
            <label className="text-[12px] text-slate-500">Career<input className={input} placeholder="e.g. Designer" value={filters.career} onChange={set("career")} data-testid="filter-career" /></label>
            <label className="text-[12px] text-slate-500">Education<input className={input} placeholder="e.g. Engineering" value={filters.education} onChange={set("education")} data-testid="filter-education" /></label>
          </div>
          <div><p className="eyebrow mb-2">Interests</p><ChipPicker testId="filter-interests" options={allInterests} value={filters.interests} onChange={set("interests")} /></div>
          <div><p className="eyebrow mb-2">Lifestyle</p><ChipPicker testId="filter-lifestyle" options={options.lifestyle} value={filters.lifestyle} onChange={set("lifestyle")} /></div>
          <div><p className="eyebrow mb-2">Languages</p><ChipPicker testId="filter-languages" options={options.languages} value={filters.languages} onChange={set("languages")} /></div>
          <div className="flex flex-wrap gap-3">
            <button type="button" data-testid="filter-apply" onClick={() => { setApplied({ ...filters }); setShowFilters(false); }}
              className="rounded-full bg-gold px-6 py-2.5 text-sm font-semibold text-obsidian">Show people</button>
            <button type="button" data-testid="filter-reset" onClick={() => { setFilters(EMPTY_FILTERS); setApplied(null); setResults(null); }}
              className="rounded-full border border-[#1a1509]/10 px-5 py-2.5 text-sm text-slate-300">Reset</button>
          </div>
        </section>
      )}

      {datingGate && (
        <div data-testid="dating-gate" className="flex flex-wrap items-center justify-between gap-4 rounded-3xl border border-date/35 bg-[#ffffff] p-5">
          <div className="flex items-center gap-3">
            <Heart className="h-6 w-6 text-date-deep" />
            <div>
              <p className="font-semibold text-slate-100">Turn on your dating profile to see dating profiles</p>
              <p className="text-sm text-slate-500">Dating is opt-in and 18+. Only other members who opted in can see yours.</p>
            </div>
          </div>
          <Link to="/profile?section=dating" className="rounded-full bg-date-deep px-5 py-2.5 text-sm font-semibold text-[#ffffff] transition-opacity hover:opacity-90">Set up dating profile</Link>
        </div>
      )}

      {error && <ErrorState message={error} onRetry={() => (applied ? search(applied) : loadSections())} />}

      {applied ? (
        <section data-testid="discover-results">
          <SectionTitle title={forParam ? `${results?.total ?? "…"} people open to ${CONNECT_INTENTS.find((o) => o.value === forParam)?.label.slice(2).toLowerCase()}` : `${results?.total ?? "…"} people match`} subtitle="Sorted by shared interests, intentions and location — reasons shown on every card."
            action={<button type="button" onClick={() => { setApplied(null); setResults(null); if (forParam) setFor(""); }} className="inline-flex items-center gap-1 text-sm text-slate-400"><X className="h-4 w-4" /> Clear filters</button>} />
          {!results ? <InlineLoader /> : (
            <>
              <PeopleGrid people={results.items} mode={mode} testId="discover-results-grid"
                empty={<p className="rounded-3xl bg-[#ffffff] p-8 text-center text-slate-500">No one matches those filters yet. Try widening them.</p>} />
              {results.has_more && (
                <div className="mt-6 text-center">
                  <button type="button" onClick={() => search(applied, results.page + 1)} data-testid="discover-load-more"
                    className="rounded-full border border-[#1a1509]/10 bg-[#ffffff] px-6 py-2.5 text-sm font-semibold text-slate-200">Show more people</button>
                </div>
              )}
            </>
          )}
        </section>
      ) : !sections ? (!error && <InlineLoader label="Finding people…" />) : (
        <div className="space-y-12">
          {SECTIONS.map(({ key, title, subtitle }) => sections.sections[key]?.length > 0 && (
            <section key={key} data-testid={`discover-section-${key}`}>
              <SectionTitle title={title} subtitle={subtitle} />
              <PeopleGrid people={sections.sections[key]} mode={mode} testId={`discover-grid-${key}`} />
            </section>
          ))}
          {sections.total === 0 && (
            <div className={cn("rounded-3xl border border-dashed border-gold/40 bg-[#ffffff] p-10 text-center")}>
              <p className="text-lg font-semibold text-slate-100">No one to show here yet</p>
              <p className="mt-1 text-sm text-slate-500">
                {mode === "DATE" ? "Dating profiles appear when both people have opted in and fit each other's preferences." : "As more people join, they'll appear here. Invite a friend!"}
              </p>
            </div>
          )}
          <p className="text-center text-[12px] text-slate-500">{sections.method}</p>
        </div>
      )}
    </div>
  );
}
