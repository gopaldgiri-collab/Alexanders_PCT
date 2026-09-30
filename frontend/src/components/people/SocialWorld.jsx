import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Compass, Sparkles, Users } from "lucide-react";
import { api } from "@/lib/api";
import { cityImage } from "@/constants/people";

/** The world as a social world: cities are where people meet. */
export const SocialWorld = () => {
  const [data, setData] = useState(null);
  useEffect(() => { api.get("/discover/world").then(({ data: d }) => setData(d)).catch(() => setData({ cities: [] })); }, []);
  if (!data) return null;
  return (
    <section data-testid="social-world" className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="eyebrow">Social world</p>
          <h1 className="display mt-2 text-3xl text-slate-100 sm:text-5xl">Explore the World</h1>
          <p className="mt-2 max-w-xl text-slate-400">Find people, experiences and places in every city. {data.total_people ? `${data.total_people} people are out exploring right now.` : ""}</p>
        </div>
        <div className="flex gap-2">
          <Link to="/discover?mode=DISCOVER" className="inline-flex items-center gap-1.5 rounded-full bg-gold px-4 py-2 text-sm font-semibold text-obsidian"><Compass className="h-4 w-4" /> Discover people</Link>
          <Link to="/experiences" className="inline-flex items-center gap-1.5 rounded-full border border-[#1a1509]/10 bg-[#ffffff] px-4 py-2 text-sm font-semibold text-slate-200"><Sparkles className="h-4 w-4" /> Experiences</Link>
        </div>
      </div>
      <div className="grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-4">
        {data.cities.map((c) => (
          <Link key={c.city_id} to={`/world/city/${c.city_id}`} data-testid={`social-city-${c.city_code}`}
            className="group relative aspect-[4/3] overflow-hidden rounded-3xl">
            <img src={cityImage(c.city_code)} alt={c.name} loading="lazy" className="h-full w-full object-cover transition-transform duration-700 group-hover:scale-105" />
            <div className="absolute inset-0 bg-gradient-to-t from-[rgba(20,14,4,0.82)] via-[rgba(20,14,4,0.2)] to-transparent" />
            {data.current_city_id === c.city_id && <span className="absolute left-3 top-3 rounded-full bg-[#ffffff] px-2.5 py-1 text-[11px] font-semibold text-gold-deep">You are here</span>}
            <div className="absolute inset-x-0 bottom-0 p-4 text-[#ffffff]">
              <p className="text-lg font-semibold">{c.name}</p>
              <p className="flex items-center gap-1 text-[12px] opacity-90"><Users className="h-3.5 w-3.5" />{c.people_active} {c.people_active === 1 ? "person" : "people"} active{c.experiences ? ` · ${c.experiences} experiences` : ""}</p>
            </div>
          </Link>
        ))}
      </div>
    </section>
  );
};
