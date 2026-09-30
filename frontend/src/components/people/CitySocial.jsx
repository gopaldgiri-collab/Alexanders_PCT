import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Building2, MapPin, Sparkles, Users } from "lucide-react";
import { api } from "@/lib/api";
import { cityImage } from "@/constants/people";
import { Chip, PeopleGrid, SectionTitle } from "@/components/people/PeopleUI";
import { ExperienceCard } from "@/components/people/ExperienceUI";

/** A city as a place where people live, meet and experience things. */
export const CitySocial = ({ cityId }) => {
  const [data, setData] = useState(null);
  useEffect(() => { api.get(`/discover/city/${cityId}`).then(({ data: d }) => setData(d)).catch(() => setData(null)); }, [cityId]);
  if (!data) return null;
  const c = data.city;
  const stats = [
    { icon: Users, label: "People", value: data.people_active, href: "#city-people" },
    { icon: Sparkles, label: "Experiences", value: data.experiences.length, href: "#city-experiences" },
    { icon: MapPin, label: "Places", value: data.places.length, href: "#city-places" },
    { icon: Building2, label: "Businesses", value: data.businesses, href: "#city-businesses" },
  ];
  return (
    <div data-testid="city-social" className="space-y-10">
      <section className="relative overflow-hidden rounded-[2rem]">
        <img src={cityImage(c.city_code)} alt={c.name} className="absolute inset-0 h-full w-full object-cover" />
        <div className="absolute inset-0 bg-gradient-to-r from-[rgba(20,14,4,0.85)] via-[rgba(20,14,4,0.5)] to-transparent" />
        <div className="relative p-7 text-[#ffffff] sm:p-12">
          <p className="text-[11px] font-semibold uppercase tracking-[0.26em] text-[#e7d6a8]">Live · Meet · Experience</p>
          <h1 className="display mt-3 text-4xl sm:text-5xl">{c.name}</h1>
          <p className="mt-2 max-w-lg text-[15px] opacity-90">Where people live, meet and do things together.</p>
          <div className="mt-6 grid max-w-2xl grid-cols-2 gap-3 sm:grid-cols-4">
            {stats.map(({ icon: Icon, label, value, href }) => (
              <a key={label} href={href} className="rounded-2xl bg-[#ffffff]/15 px-4 py-3 backdrop-blur transition hover:bg-[#ffffff]/25">
                <Icon className="h-4 w-4" /><p className="mt-1 text-xl font-semibold">{value}</p><p className="text-[12px] opacity-90">{label}</p>
              </a>
            ))}
          </div>
        </div>
      </section>

      <section id="city-people" data-testid="city-people">
        <SectionTitle title={`People in ${c.name}`} subtitle="City-level only — precise location is never shared."
          action={<Link to="/discover?mode=DISCOVER" className="text-sm font-semibold text-gold-deep">Discover more</Link>} />
        <PeopleGrid people={data.people} onRemove={false}
          empty={<p className="rounded-2xl bg-[#ffffff] p-5 text-sm text-slate-500">No one here is publicly visible right now. Travel here and be the first to say hello.</p>} />
      </section>

      {data.popular_activities.length > 0 && (
        <section data-testid="city-activities">
          <SectionTitle title="Popular activities here" subtitle="What people in this city love." />
          <div className="flex flex-wrap gap-2">
            {data.popular_activities.map((a) => <Chip key={a.interest}>{a.interest} · {a.people}</Chip>)}
          </div>
        </section>
      )}

      <section id="city-experiences" data-testid="city-experiences">
        <SectionTitle title={`Experiences in ${c.name}`} action={<Link to="/experiences" className="text-sm font-semibold text-gold-deep">Plan one</Link>} />
        {data.experiences.length ? (
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">{data.experiences.map((e) => <ExperienceCard key={e.experience_id} experience={e} />)}</div>
        ) : <p className="rounded-2xl bg-[#ffffff] p-5 text-sm text-slate-500">Nothing planned here yet — host the first coffee, dinner or city walk.</p>}
      </section>

      {data.places.length > 0 && (
        <section id="city-places" data-testid="city-places">
          <SectionTitle title="Places to meet" />
          <div className="flex flex-wrap gap-2">
            {data.places.map((p) => (
              <Link key={p.place_id} to={`/world/place/${p.place_id}`} className="rounded-full border border-[#1a1509]/10 bg-[#ffffff] px-4 py-2 text-[13px] text-slate-300 hover:border-gold/50">📍 {p.name}</Link>
            ))}
          </div>
        </section>
      )}
      <div id="city-businesses" />
    </div>
  );
};
