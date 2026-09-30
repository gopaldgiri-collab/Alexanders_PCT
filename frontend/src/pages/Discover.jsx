import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Heart, MapPin, SlidersHorizontal, X } from "lucide-react";
import { api, apiMessage } from "@/lib/api";
import { ErrorState, InlineLoader } from "@/components/alexander/States";
import { ChipPicker, ModeTiles, PeopleGrid, PersonCard, SectionTitle } from "@/components/people/PeopleUI";
import { TagPicker } from "@/components/people/ProfileDepth";
import { Sheet, SheetContent, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { LOOKING_FOR } from "@/constants/people";
import { cn } from "@/lib/utils";

const SECTIONS = [
  { key: "recommended", title: "Recommended for you", subtitle: "Shared interests, intentions and lifestyle." },
  { key: "nearby", title: "People near you", subtitle: "City-level only — precise location is never shared." },
  { key: "similar_interests", title: "People with your interests", subtitle: "People who love what you love." },
  { key: "same_movies", title: "People who love the same movies", subtitle: "Suggested because you share film tastes." },
  { key: "same_books", title: "People who love the same books", subtitle: "Readers with overlapping shelves." },
  { key: "same_sports", title: "People who follow the same sports", subtitle: "Match-day company and training partners." },
  { key: "friendship", title: "People looking for friendship", subtitle: "No dating required." },
  { key: "activity_partners", title: "People looking for activity partners", subtitle: "Sports, events, games, study and creative partners." },
  { key: "want_to_travel", title: "People who want to travel", subtitle: "Travel partners and people dreaming of the same places." },
  { key: "exploring_your_city", title: "People exploring your city", subtitle: "In the same Alexander city as you right now." },
  { key: "been_where_you_want", title: "Been where you want to go", subtitle: "Ask them for tips before your trip." },
  { key: "similar_answers", title: "People with similar answers", subtitle: "You answered a profile question the same way." },
  { key: "new_people", title: "New people", subtitle: "Recently active on Alexanders.life." },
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
  { value: "TRAVEL", label: "✈️ Travel partners" },
  { value: "SPORTS", label: "🏏 Sports partners" },
  { value: "STUDY", label: "📚 Study partners" },
  { value: "CREATIVE", label: "🎨 Creative partners" },
  { value: "GAMING", label: "🎮 Gaming partners" },
  { value: "EVENTS", label: "🎉 Event partners" },
  { value: "MEETING_PEOPLE", label: "🌎 Meeting people" },
];
const ACTIVITY_FOR = ["ACTIVITIES", "SPORTS", "STUDY", "CREATIVE", "GAMING", "EVENTS"];

/* Location presets per mode. `kind` maps to the API: distance | country | city | destination. */
const LOC = {
  ANYWHERE: { label: "Anywhere", distance: "ANYWHERE" },
  SAME_CITY: { label: "My city", distance: "SAME_CITY" },
  NEARBY: { label: "Nearby", distance: "NEARBY" },
  SAME_COUNTRY: { label: "My country", distance: "SAME_COUNTRY" },
  WITHIN_25: { label: "Within 25 km", distance: "WITHIN_25" },
  WITHIN_50: { label: "Within 50 km", distance: "WITHIN_50" },
  WITHIN_100: { label: "Within 100 km", distance: "WITHIN_100" },
  COUNTRY: { label: "Choose country", kind: "country" },
  CITY: { label: "Choose city", kind: "city" },
  DESTINATION: { label: "Travel destination", kind: "destination" },
};
const presetsFor = (mode, forParam) => {
  if (mode === "DATE") return ["NEARBY", "SAME_CITY", "WITHIN_25", "WITHIN_50", "WITHIN_100", "CITY", "ANYWHERE"];
  if (mode === "CONNECT" && ACTIVITY_FOR.includes(forParam)) return ["NEARBY", "SAME_CITY", "CITY", "DESTINATION", "ANYWHERE"];
  if (mode === "CONNECT") return ["NEARBY", "SAME_CITY", "SAME_COUNTRY", "DESTINATION", "ANYWHERE"];
  return ["ANYWHERE", "SAME_CITY", "NEARBY", "SAME_COUNTRY", "COUNTRY", "CITY"];
};

const input = "w-full rounded-xl border border-[#1a1509]/10 bg-[#ffffff] px-3 py-2.5 text-sm text-slate-100 outline-none focus:border-gold/60";
const EMPTY_FILTERS = { looking_for: [], age_min: "", age_max: "", loc: "ANYWHERE", country: "", region: "", city: "", destination: "",
  interests: [], lifestyle: [], intent: "", languages: [], travel: "", career: "", education: "", q: "" };

function toQuery(f) {
  const q = {};
  const preset = LOC[f.loc] || LOC.ANYWHERE;
  if (preset.distance && preset.distance !== "ANYWHERE") q.distance = preset.distance;
  if (preset.kind === "country" && f.country) { q.country = f.country; if (f.region) q.region = f.region; }
  if (preset.kind === "city" && f.city) q.city = f.city;
  if (preset.kind === "destination" && f.destination) q.destination = f.destination;
  ["looking_for", "interests", "lifestyle", "languages"].forEach((k) => { if (f[k]?.length) q[k] = f[k].join(","); });
  ["age_min", "age_max", "intent", "travel", "career", "education", "q"].forEach((k) => { if (f[k]) q[k] = f[k]; });
  return q;
}

function useIsMobile() {
  const query = "(max-width: 1023px)";
  const [m, setM] = useState(() => typeof window !== "undefined" && window.matchMedia(query).matches);
  useEffect(() => {
    const mq = window.matchMedia(query);
    const on = () => setM(mq.matches);
    mq.addEventListener("change", on);
    return () => mq.removeEventListener("change", on);
  }, []);
  return m;
}

const HRail = ({ people, mode, testId }) => (
  <div data-testid={testId} className="-mx-4 flex snap-x snap-mandatory gap-4 overflow-x-auto px-4 pb-3 no-scrollbar sm:-mx-0 sm:px-0">
    {people.map((p) => (
      <div key={p.alexander_id} className="w-[78%] shrink-0 snap-start sm:w-[280px]"><PersonCard person={p} mode={mode} /></div>
    ))}
  </div>
);

export default function Discover() {
  const [params, setParams] = useSearchParams();
  const mode = (params.get("mode") || "ALL").toUpperCase();
  const forParam = params.get("for") || "";
  const fromFor = useRef(false);
  const isMobile = useIsMobile();
  const [options, setOptions] = useState(null);
  const [locations, setLocations] = useState(null);
  const [sections, setSections] = useState(null);
  const [results, setResults] = useState(null);
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [applied, setApplied] = useState(null);
  const [showFilters, setShowFilters] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    api.get("/people/options").then(({ data }) => setOptions(data)).catch(() => {});
    api.get("/discover/locations").then(({ data }) => setLocations(data)).catch(() => {});
  }, []);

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
    try {
      const { data } = await api.get("/discover/people", { params: { mode, page, ...toQuery(f) } });
      setResults((prev) => (page > 1 && prev ? { ...data, items: [...prev.items, ...data.items] } : data));
    } catch (err) { setError(apiMessage(err)); }
  }, [mode]);

  useEffect(() => {
    // Friendship / networking / partners are first-class — one tap, no dating needed.
    if (forParam) { fromFor.current = true; setResults(null); setApplied({ ...EMPTY_FILTERS, looking_for: [forParam] }); }
    else if (fromFor.current) { fromFor.current = false; setApplied(null); setResults(null); }
  }, [forParam]);

  useEffect(() => {
    if (applied) search(applied); else loadSections();
  }, [mode, applied, search, loadSections]);

  const activeCount = useMemo(() => (applied ? Object.keys(toQuery(applied)).length : 0), [applied]);
  const setMode = (m) => setParams(m === "ALL" ? {} : { mode: m });
  const setFor = (v) => setParams(v ? { mode: "CONNECT", for: v } : { mode: "CONNECT" });
  const set = (k) => (v) => setFilters((f) => ({ ...f, [k]: v?.target ? v.target.value : v }));
  const datingGate = mode === "DATE" && (sections || results) && !(sections || results).viewer_dating_enabled;
  const presets = presetsFor(mode, forParam);
  const countries = locations?.directory || [];
  const regions = countries.find((c) => c.country === filters.country)?.regions || [];
  const allCities = countries.flatMap((c) => c.regions.flatMap((r) => r.cities));
  const appliedLoc = applied && LOC[applied.loc] && applied.loc !== "ANYWHERE" ? LOC[applied.loc].label : null;

  const quickLocation = (key) => {
    const next = { ...(applied || EMPTY_FILTERS), loc: key };
    setFilters(next);
    setResults(null);
    setApplied(key === "ANYWHERE" && !Object.keys(toQuery({ ...next, loc: "ANYWHERE" })).length ? null : next);
  };

  const filterBody = options && (
    <div className="space-y-6" data-testid="discover-filters">
      <div>
        <p className="eyebrow mb-2">Location</p>
        <div className="flex flex-wrap gap-2" data-testid="filter-location-presets">
          {presets.map((k) => (
            <button key={k} type="button" onClick={() => set("loc")(k)} data-testid={`filter-loc-${k.toLowerCase()}`}
              className={cn("rounded-full border px-3.5 py-2 text-[13px] transition", filters.loc === k ? "border-gold bg-gold/[0.16] font-medium text-gold-deep" : "border-[#1a1509]/10 bg-[#ffffff] text-slate-300")}>
              {LOC[k].label}
            </button>
          ))}
        </div>
        {LOC[filters.loc]?.kind === "country" && (
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            <select className={input} value={filters.country} onChange={(e) => setFilters((f) => ({ ...f, country: e.target.value, region: "" }))} data-testid="filter-country">
              <option value="">Choose a country…</option>{countries.map((c) => <option key={c.country} value={c.country}>{c.country}</option>)}
            </select>
            <select className={input} value={filters.region} onChange={set("region")} disabled={!regions.length} data-testid="filter-region">
              <option value="">Any state / region</option>{regions.map((r) => <option key={r.region} value={r.region}>{r.region}</option>)}
            </select>
          </div>
        )}
        {LOC[filters.loc]?.kind === "city" && (
          <>
            <input className={cn(input, "mt-3")} list="discover-city-list" placeholder="e.g. Pune, Dubai, London" value={filters.city} onChange={set("city")} data-testid="filter-city" />
            <datalist id="discover-city-list">{allCities.map((c) => <option key={c} value={c} />)}</datalist>
          </>
        )}
        {LOC[filters.loc]?.kind === "destination" && (
          <input className={cn(input, "mt-3")} placeholder="Where are you going? e.g. Goa, Japan" value={filters.destination} onChange={set("destination")} data-testid="filter-destination" />
        )}
        <p className="mt-2 text-[11px] text-slate-500">{locations?.note || "Approximate, city-level only."}{locations?.mine?.city ? ` Your city: ${locations.mine.city}.` : " Add your city on your profile for nearby results."}</p>
      </div>
      <div>
        <p className="eyebrow mb-2">Looking for</p>
        <ChipPicker testId="filter-looking-for" options={LOOKING_FOR} value={filters.looking_for} onChange={set("looking_for")} />
      </div>
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-2">
        <label className="text-[12px] text-slate-500">Age from<input type="number" inputMode="numeric" min={18} max={100} className={input} value={filters.age_min} onChange={set("age_min")} data-testid="filter-age-min" /></label>
        <label className="text-[12px] text-slate-500">Age to<input type="number" inputMode="numeric" min={18} max={100} className={input} value={filters.age_max} onChange={set("age_max")} data-testid="filter-age-max" /></label>
        {mode !== "CONNECT" && (
          <label className="col-span-2 text-[12px] text-slate-500">Relationship intent
            <select className={input} value={filters.intent} onChange={set("intent")} data-testid="filter-intent">
              <option value="">Any</option>
              {options.dating_intents.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
            </select>
          </label>
        )}
        <label className="text-[12px] text-slate-500">Career<input className={input} placeholder="e.g. Designer" value={filters.career} onChange={set("career")} data-testid="filter-career" /></label>
        <label className="text-[12px] text-slate-500">Education<input className={input} placeholder="e.g. Engineering" value={filters.education} onChange={set("education")} data-testid="filter-education" /></label>
        <label className="col-span-2 text-[12px] text-slate-500">Travel style or dream trip<input className={input} placeholder="e.g. Backpacking, Japan" value={filters.travel} onChange={set("travel")} data-testid="filter-travel" /></label>
      </div>
      <div><p className="eyebrow mb-2">Interests & activities</p><TagPicker testId="filter-interests" groups={options.interest_groups} value={filters.interests} onChange={set("interests")} max={10} allowCustom={false} /></div>
      <div><p className="eyebrow mb-2">Languages</p><ChipPicker testId="filter-languages" options={options.languages} value={filters.languages} onChange={set("languages")} /></div>
      <div><p className="eyebrow mb-2">Lifestyle</p><ChipPicker testId="filter-lifestyle" options={options.lifestyle} value={filters.lifestyle} onChange={set("lifestyle")} /></div>
      {mode === "DATE" && <p className="rounded-2xl bg-date-pale px-4 py-3 text-[12px] text-date-deep">Dating results only include adults (18+) who opted in and fit each other's preferences.</p>}
    </div>
  );

  return (
    <div data-testid="discover-page" className="space-y-8 sm:space-y-10">
      <header className="space-y-4 sm:space-y-5">
        <div className="flex items-end justify-between gap-4">
          <div>
            <p className="eyebrow">Discover</p>
            <h1 className="display mt-1 text-2xl text-slate-100 sm:mt-2 sm:text-4xl">Discover People</h1>
            <p className="mt-1 hidden max-w-xl text-slate-400 sm:block">Find people who match your interests, lifestyle and intentions.</p>
          </div>
          <button type="button" onClick={() => { setFilters(applied || { ...EMPTY_FILTERS, looking_for: forParam ? [forParam] : [] }); setShowFilters(true); }} data-testid="discover-filters-toggle"
            className="inline-flex min-h-[44px] shrink-0 items-center gap-2 rounded-full border border-[#1a1509]/10 bg-[#ffffff] px-4 py-2.5 text-sm font-semibold text-slate-200 hover:border-gold/50">
            <SlidersHorizontal className="h-4 w-4" /> Filters{activeCount ? ` · ${activeCount}` : ""}
          </button>
        </div>
        <ModeTiles active={mode} onSelect={(m) => setMode(mode === m ? "ALL" : m)} compact />
        <p data-testid="discover-mode-copy" className="text-sm text-slate-500">{MODE_COPY[mode] || MODE_COPY.ALL}</p>
        {mode === "CONNECT" && (
          <div className="-mx-4 flex gap-2 overflow-x-auto px-4 pb-1 no-scrollbar sm:mx-0 sm:flex-wrap sm:px-0" data-testid="connect-intents">
            {CONNECT_INTENTS.map((o) => (
              <button key={o.value} type="button" onClick={() => setFor(forParam === o.value ? "" : o.value)}
                data-testid={`connect-intent-${o.value.toLowerCase()}`}
                className={cn("shrink-0 rounded-full border px-4 py-2 text-[13px] font-medium transition",
                  forParam === o.value ? "border-connect-deep/60 bg-connect-pale text-connect-deep" : "border-[#1a1509]/10 bg-[#ffffff] text-slate-300 hover:border-connect/60")}>
                {o.label}
              </button>
            ))}
          </div>
        )}
        {/* One-tap location chips */}
        <div className="-mx-4 flex items-center gap-2 overflow-x-auto px-4 no-scrollbar sm:mx-0 sm:px-0" data-testid="discover-quick-location">
          <MapPin className="h-4 w-4 shrink-0 text-slate-500" />
          {presets.filter((k) => LOC[k].distance).map((k) => {
            const on = (applied?.loc || "ANYWHERE") === k;
            return (
              <button key={k} type="button" onClick={() => quickLocation(k)} data-testid={`quick-loc-${k.toLowerCase()}`}
                className={cn("shrink-0 rounded-full px-3.5 py-1.5 text-[12px] font-semibold transition", on ? "bg-[#1a1509] text-[#ffffff]" : "bg-[#f4efe5] text-slate-400")}>
                {LOC[k].label}
              </button>
            );
          })}
        </div>
      </header>

      <Sheet open={showFilters} onOpenChange={setShowFilters}>
        <SheetContent side={isMobile ? "bottom" : "right"} data-testid="discover-filter-sheet"
          className={cn("flex flex-col gap-0 bg-[#faf7f1] p-0", isMobile ? "max-h-[90vh] rounded-t-3xl" : "w-full sm:max-w-md")}>
          <SheetHeader className="border-b border-[#1a1509]/[0.07] px-5 py-4 text-left">
            {isMobile && <span className="mx-auto mb-2 block h-1.5 w-10 rounded-full bg-[#1a1509]/15" />}
            <SheetTitle className="text-lg text-slate-100">Filters</SheetTitle>
          </SheetHeader>
          <div className="flex-1 overflow-y-auto px-5 py-5">{filterBody || <InlineLoader />}</div>
          <div className="flex gap-3 border-t border-[#1a1509]/[0.07] bg-[#ffffff] px-5 py-4 pb-[max(1rem,env(safe-area-inset-bottom))]">
            <button type="button" data-testid="filter-reset" onClick={() => { setFilters(EMPTY_FILTERS); setApplied(null); setResults(null); setShowFilters(false); }}
              className="min-h-[48px] rounded-full border border-[#1a1509]/10 px-5 text-sm text-slate-300">Reset</button>
            <button type="button" data-testid="filter-apply" onClick={() => { setResults(null); setApplied({ ...filters }); setShowFilters(false); }}
              className="min-h-[48px] flex-1 rounded-full bg-gold px-6 text-sm font-semibold text-obsidian">Show people</button>
          </div>
        </SheetContent>
      </Sheet>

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
          <SectionTitle title={forParam ? `${results?.total ?? "…"} people open to ${CONNECT_INTENTS.find((o) => o.value === forParam)?.label.slice(2).trim().toLowerCase()}` : `${results?.total ?? "…"} people match`}
            subtitle={`${appliedLoc ? `${appliedLoc} · ` : ""}Sorted by shared interests, intentions and location — reasons shown on every card.`}
            action={<button type="button" onClick={() => { setApplied(null); setResults(null); setFilters(EMPTY_FILTERS); if (forParam) setFor(""); }} className="inline-flex items-center gap-1 text-sm text-slate-400" data-testid="discover-clear-filters"><X className="h-4 w-4" /> Clear</button>} />
          {!results ? <InlineLoader /> : (
            <>
              <PeopleGrid people={results.items} mode={mode} testId="discover-results-grid"
                empty={<p className="rounded-3xl bg-[#ffffff] p-8 text-center text-slate-500">No one matches those filters yet. Try a wider location or fewer filters.</p>} />
              {results.has_more && (
                <div className="mt-6 text-center">
                  <button type="button" onClick={() => search(applied, results.page + 1)} data-testid="discover-load-more"
                    className="min-h-[44px] rounded-full border border-[#1a1509]/10 bg-[#ffffff] px-6 py-2.5 text-sm font-semibold text-slate-200">Show more people</button>
                </div>
              )}
            </>
          )}
        </section>
      ) : !sections ? (!error && <InlineLoader label="Finding people…" />) : (
        <div className="space-y-10">
          {SECTIONS.map(({ key, title, subtitle }) => sections.sections[key]?.length > 0 && (
            <section key={key} data-testid={`discover-section-${key}`}>
              <SectionTitle title={title} subtitle={subtitle} />
              <HRail people={sections.sections[key]} mode={mode} testId={`discover-grid-${key}`} />
            </section>
          ))}
          {sections.total === 0 && (
            <div className="rounded-3xl border border-dashed border-gold/40 bg-[#ffffff] p-10 text-center">
              <p className="text-lg font-semibold text-slate-100">No one to show here yet</p>
              <p className="mt-1 text-sm text-slate-500">
                {mode === "DATE" ? "Dating profiles appear when both people have opted in and fit each other's preferences." : "As more people join, they'll appear here. Invite a friend!"}
              </p>
            </div>
          )}
          <p className="text-center text-[12px] text-slate-500">{sections.method} Suggestions are rules-based — not a prediction.</p>
        </div>
      )}
    </div>
  );
}
