import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Building2, Briefcase, Home as HomeIcon, MapPin, MessageCircle, Sparkles } from "lucide-react";
import { api, apiMessage } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { ErrorState, InlineLoader } from "@/components/alexander/States";
import {
  CompletenessCard, ModeTiles, PeopleGrid, PersonPhoto, SectionTitle,
} from "@/components/people/PeopleUI";
import { CreateExperienceDialog, ExperienceCard } from "@/components/people/ExperienceUI";
import { cityImage, greeting } from "@/constants/people";
import { formatRelative } from "@/lib/format";

const Stat = ({ label, value, to, testId }) => (
  <Link to={to} data-testid={testId} className="rounded-2xl border border-[#1a1509]/[0.07] bg-[#ffffff] px-4 py-3 transition hover:border-gold/40">
    <p className="text-xl font-semibold text-slate-100">{value}</p>
    <p className="text-[12px] text-slate-500">{label}</p>
  </Link>
);

export default function Dashboard() {
  const { session } = useAuth();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [creating, setCreating] = useState(false);

  const load = useCallback(async () => {
    setError("");
    try {
      const { data: payload } = await api.get("/discover/home");
      setData(payload);
    } catch (err) {
      setError(apiMessage(err));
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const name = session?.identity?.alexander_id || "Alexander";

  return (
    <div data-testid="dashboard-page" className="space-y-12">
      <section className="lux-hero relative overflow-hidden rounded-[2rem] p-6 sm:p-10">
        <p className="eyebrow">Alexanders.life</p>
        <h1 data-testid="dashboard-greeting" className="display mt-3 text-3xl text-slate-100 sm:text-5xl">
          {greeting()}, <span className="gold-text">{name}</span>.
        </h1>
        <p className="mt-3 max-w-xl text-base text-slate-400 sm:text-lg">What are you looking for today?</p>
        <div className="mt-7"><ModeTiles /></div>
        {data?.stats && (
          <div className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-4">
            <Stat label="Connections" value={data.stats.connections} to="/connections" testId="stat-connections" />
            <Stat label="Requests waiting" value={data.stats.pending_requests} to="/connections?tab=requests" testId="stat-requests" />
            <Stat label="Matches" value={data.stats.matches} to="/connections?tab=matches" testId="stat-matches" />
            <Stat label="Profile views this week" value={data.stats.profile_views_week} to="/profile" testId="stat-views" />
          </div>
        )}
      </section>

      {error && <ErrorState message={error} onRetry={load} />}
      {!data && !error && <InlineLoader label="Finding people for you…" />}

      {data && (
        <>
          <CompletenessCard completeness={data.completeness} />

          <section data-testid="people-for-you">
            <SectionTitle title="People recommended for you" subtitle="Based on shared interests, what you’re looking for and where you are."
              action={<Link to="/discover" className="inline-flex items-center gap-1 text-sm font-semibold text-gold-deep">Discover more <ArrowRight className="h-4 w-4" /></Link>} />
            <PeopleGrid people={data.people_for_you} testId="people-for-you-grid"
              empty={
                <div className="rounded-3xl border border-dashed border-gold/40 bg-[#ffffff] p-8 text-center">
                  <p className="text-base font-semibold text-slate-100">Your people are on their way.</p>
                  <p className="mt-1 text-sm text-slate-500">Add interests and what you’re looking for so we can introduce you to the right people.</p>
                  <Link to="/profile" className="mt-4 inline-flex rounded-full bg-gold px-5 py-2.5 text-sm font-semibold text-obsidian">Complete my profile</Link>
                </div>
              } />
          </section>

          <div className="grid gap-8 xl:grid-cols-2">
            <section data-testid="new-connections">
              <SectionTitle title="New connections" action={<Link to="/connections" className="text-sm font-semibold text-gold-deep">All connections</Link>} />
              {data.new_connections.length ? (
                <ul className="grid grid-cols-3 gap-3 sm:grid-cols-6 xl:grid-cols-3">
                  {data.new_connections.map((p) => (
                    <li key={p.alexander_id}>
                      <Link to={`/person/${p.alexander_id}`} className="block">
                        <div className="aspect-square overflow-hidden rounded-2xl"><PersonPhoto src={p.avatar_url} alt={p.alexander_id} /></div>
                        <p className="mt-1.5 truncate text-[12px] font-medium text-slate-200">{p.alexander_id}</p>
                      </Link>
                    </li>
                  ))}
                </ul>
              ) : <p className="rounded-2xl bg-[#ffffff] p-5 text-sm text-slate-500">When someone accepts your request, they’ll appear here.</p>}
            </section>

            <section data-testid="active-conversations">
              <SectionTitle title="Active conversations" action={<Link to="/messages" className="text-sm font-semibold text-gold-deep">Messages</Link>} />
              {data.active_conversations.length ? (
                <ul className="divide-y divide-[#1a1509]/[0.06] overflow-hidden rounded-3xl border border-[#1a1509]/[0.07] bg-[#ffffff]">
                  {data.active_conversations.map((c) => (
                    <li key={c.conversation_id}>
                      <Link to={`/messages?conversation=${c.conversation_id}`} className="flex items-center gap-3 px-4 py-3 hover:bg-[#faf7f1]">
                        <div className="h-11 w-11 shrink-0 overflow-hidden rounded-full"><PersonPhoto src={c.citizen?.avatar_url} alt={c.citizen?.alexander_id} rounded="rounded-full" /></div>
                        <div className="min-w-0 flex-1">
                          <p className="truncate text-sm font-semibold text-slate-100">{c.citizen?.alexander_id}</p>
                          <p className="truncate text-[13px] text-slate-500">{c.last_message_mine ? "You: " : ""}{c.last_message_preview}</p>
                        </div>
                        <div className="text-right">
                          <p className="text-[11px] text-slate-500">{formatRelative(c.last_message_at)}</p>
                          {c.unread > 0 && <span className="mt-1 inline-grid h-5 min-w-5 place-items-center rounded-full bg-gold px-1.5 text-[10px] font-semibold text-obsidian">{c.unread}</span>}
                        </div>
                      </Link>
                    </li>
                  ))}
                </ul>
              ) : (
                <div className="flex items-center gap-3 rounded-2xl bg-[#ffffff] p-5 text-sm text-slate-500">
                  <MessageCircle className="h-5 w-5 text-gold-deep" /> Connect with someone, then start a conversation.
                </div>
              )}
            </section>
          </div>

          <section data-testid="upcoming-experiences">
            <SectionTitle title="Upcoming experiences" subtitle="Don't just match — do something together."
              action={<button type="button" onClick={() => setCreating(true)} data-testid="dashboard-create-experience"
                className="inline-flex items-center gap-1.5 rounded-full bg-gold px-4 py-2 text-sm font-semibold text-obsidian"><Sparkles className="h-4 w-4" /> Plan one</button>} />
            {data.experience_invitations.length > 0 && (
              <p className="mb-3 rounded-2xl bg-gold/[0.1] px-4 py-3 text-sm text-gold-deep">
                You have {data.experience_invitations.length} experience invitation{data.experience_invitations.length > 1 ? "s" : ""}. <Link to="/experiences?tab=invitations" className="font-semibold underline">Review</Link>
              </p>
            )}
            {data.upcoming_experiences.length ? (
              <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                {data.upcoming_experiences.map((e) => <ExperienceCard key={e.experience_id} experience={e} />)}
              </div>
            ) : <p className="rounded-2xl bg-[#ffffff] p-5 text-sm text-slate-500">Nothing planned yet. <Link to="/experiences" className="font-semibold text-gold-deep">Browse experiences</Link> or plan your own.</p>}
          </section>

          <section data-testid="explore-your-world">
            <SectionTitle title="Explore your world" subtitle="Cities are where people meet."
              action={<Link to="/world" className="text-sm font-semibold text-gold-deep">Open the world</Link>} />
            <div className="grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-6">
              {data.world.map((c) => (
                <Link key={c.city_id} to={`/world/city/${c.city_id}`} data-testid={`world-city-${c.city_code}`}
                  className="group relative aspect-[3/4] overflow-hidden rounded-3xl">
                  <img src={cityImage(c.city_code)} alt={c.name} className="h-full w-full object-cover transition-transform duration-700 group-hover:scale-105" loading="lazy" />
                  <div className="absolute inset-0 bg-gradient-to-t from-[rgba(20,14,4,0.8)] to-transparent" />
                  <div className="absolute inset-x-0 bottom-0 p-4 text-[#ffffff]">
                    <p className="text-base font-semibold">{c.name}</p>
                    <p className="text-[12px] opacity-90">{c.people_active} {c.people_active === 1 ? "person" : "people"} here{c.experiences ? ` · ${c.experiences} experiences` : ""}</p>
                  </div>
                </Link>
              ))}
            </div>
          </section>

          <section data-testid="your-digital-life" className="rounded-3xl border border-[#1a1509]/[0.07] bg-[#ffffff] p-6">
            <SectionTitle title="My digital life" subtitle="A digital world where your social life continues beyond the profile." />
            <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
              <Link to="/my-home" className="rounded-2xl bg-[#faf7f1] p-4 hover:bg-[#f4efe5]"><MapPin className="h-5 w-5 text-gold-deep" /><p className="mt-2 text-sm font-semibold text-slate-100">{data.digital_life.current_city || "Choose a city"}</p><p className="text-[12px] text-slate-500">Where you are</p></Link>
              <Link to="/my-home" className="rounded-2xl bg-[#faf7f1] p-4 hover:bg-[#f4efe5]"><HomeIcon className="h-5 w-5 text-gold-deep" /><p className="mt-2 text-sm font-semibold text-slate-100">{data.digital_life.has_home ? "Home set" : "No home yet"}</p><p className="text-[12px] text-slate-500">My Life</p></Link>
              <Link to="/work" className="rounded-2xl bg-[#faf7f1] p-4 hover:bg-[#f4efe5]"><Briefcase className="h-5 w-5 text-gold-deep" /><p className="mt-2 text-sm font-semibold text-slate-100">Work & collaborate</p><p className="text-[12px] text-slate-500">Meet people through work</p></Link>
              <Link to="/business" className="rounded-2xl bg-[#faf7f1] p-4 hover:bg-[#f4efe5]"><Building2 className="h-5 w-5 text-gold-deep" /><p className="mt-2 text-sm font-semibold text-slate-100">{data.digital_life.businesses ? `${data.digital_life.businesses} business${data.digital_life.businesses > 1 ? "es" : ""}` : "Build something"}</p><p className="text-[12px] text-slate-500">Business</p></Link>
            </div>
          </section>
        </>
      )}

      <CreateExperienceDialog open={creating} onOpenChange={setCreating} onCreated={load} />
    </div>
  );
}
