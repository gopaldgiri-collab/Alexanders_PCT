import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { ArrowLeft, CalendarDays, Clock, MapPin, Share2, Sparkles, Users } from "lucide-react";
import { toast } from "sonner";
import { api, apiMessage } from "@/lib/api";
import { ErrorState, InlineLoader, LoadingScreen } from "@/components/alexander/States";
import { ReportDialog } from "@/components/alexander/ReportDialog";
import { PersonPhoto, SectionTitle } from "@/components/people/PeopleUI";
import { CreateExperienceDialog, ExperienceCard } from "@/components/people/ExperienceUI";
import { GroupChat } from "@/components/people/GroupChat";
import { EXPERIENCE_EMOJI, PEOPLE_IMAGES } from "@/constants/people";
import { ShareButtons } from "@/components/people/InviteCard";
import { formatDateTime } from "@/lib/format";
import { cn } from "@/lib/utils";

const SECTIONS = [
  { key: "for_you", title: "For you", subtitle: "Suggested because they match your interests." },
  { key: "popular", title: "Popular experiences" },
  { key: "happening_soon", title: "Happening soon" },
  { key: "looking_for_company", title: "People looking for company" },
  { key: "near_you", title: "Activities near you" },
  { key: "digital", title: "Digital experiences" },
  { key: "travel", title: "Travel experiences" },
];

const GROUP_EMOJI = { FOOD: "🍽", COFFEE: "☕", SPORTS: "🏏", MOVIES: "🎬", MUSIC: "🎵", TRAVEL: "✈️", FITNESS: "💪", ART: "🎨", GAMING: "🎮", LEARNING: "📚", OUTDOOR: "⛰", SOCIAL: "🎉" };

export function shareExperience(e) {
  const url = `${process.env.REACT_APP_BACKEND_URL}/api/public/share/experience/${e.experience_id}`;
  if (navigator.share) {
    navigator.share({ title: e.title, text: `${e.title} on Alexanders.life`, url }).catch(() => {});
  } else {
    navigator.clipboard?.writeText(url).then(() => toast.success("Share link copied."), () => toast.message(url));
  }
}

export function Experiences() {
  const [params, setParams] = useSearchParams();
  const tab = params.get("tab") || "browse";
  const group = (params.get("group") || "").toUpperCase();
  const setGroup = (g) => setParams(g ? { group: g } : {});
  const [data, setData] = useState(null);
  const [mine, setMine] = useState(null);
  const [invites, setInvites] = useState(null);
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  const load = useCallback(async () => {
    setError("");
    try {
      const [b, m, i] = await Promise.all([
        api.get("/experiences", { params: group ? { group } : {} }), api.get("/experiences/mine"), api.get("/experiences/invitations"),
      ]);
      setData(b.data); setMine(m.data); setInvites(i.data);
    } catch (err) { setError(apiMessage(err)); }
  }, [group]);
  useEffect(() => { load(); }, [load]);

  const respond = async (id, action) => {
    try {
      const { data: res } = await api.post(`/experiences/invitations/${id}/${action}`);
      toast.success(action === "accept" ? "You're going! Enjoy it together." : "Invitation declined.");
      if (action === "accept" && res.experience) navigate(`/experiences/${res.experience.experience_id}`); else load();
    } catch (err) { toast.error(apiMessage(err)); }
  };

  const empty = data && SECTIONS.every(({ key }) => !data.sections[key]?.length);

  return (
    <div data-testid="experiences-page" className="space-y-10">
      <section className="relative overflow-hidden rounded-[2rem]">
        <img src={PEOPLE_IMAGES.friendsTable} alt="Friends sharing a table" className="absolute inset-0 h-full w-full object-cover" />
        <div className="absolute inset-0 bg-gradient-to-r from-[rgba(20,14,4,0.85)] via-[rgba(20,14,4,0.55)] to-transparent" />
        <div className="relative max-w-xl p-7 text-[#ffffff] sm:p-12">
          <p className="text-[11px] font-semibold uppercase tracking-[0.26em] text-[#e7d6a8]">Experiences</p>
          <h1 className="display mt-3 text-3xl sm:text-5xl">Don’t just match. Do something together.</h1>
          <p className="mt-3 text-[15px] opacity-90">Coffee, dinner, a drive, a city to explore — invite your connections or find people looking for company.</p>
          <button type="button" onClick={() => setCreating(true)} data-testid="experiences-create"
            className="mt-6 inline-flex items-center gap-2 rounded-full bg-gold px-6 py-3 text-sm font-semibold text-obsidian"><Sparkles className="h-4 w-4" /> Create an experience</button>
        </div>
      </section>

      <nav className="flex gap-2 overflow-x-auto">
        {[["browse", "Browse"], ["mine", `My experiences${mine?.upcoming?.length ? ` · ${mine.upcoming.length}` : ""}`], ["invitations", `Invitations${invites?.total ? ` · ${invites.total}` : ""}`]].map(([id, label]) => (
          <button key={id} type="button" onClick={() => setParams({ tab: id })} data-testid={`experiences-tab-${id}`}
            className={cn("whitespace-nowrap rounded-full px-5 py-2.5 text-sm font-semibold", tab === id ? "bg-[#1a1509] text-[#faf7f1]" : "border border-[#1a1509]/10 bg-[#ffffff] text-slate-300")}>{label}</button>
        ))}
      </nav>

      {error && <ErrorState message={error} onRetry={load} />}
      {!data && !error && <InlineLoader />}

      {data && tab === "browse" && (
        <>
          <div className="flex gap-2 overflow-x-auto pb-1">
            <button type="button" onClick={() => setGroup("")} className={cn("whitespace-nowrap rounded-full border px-4 py-2 text-[13px]", !group ? "border-gold bg-gold/[0.12] text-gold-deep" : "border-[#1a1509]/10 bg-[#ffffff] text-slate-400")}>All</button>
            {(data.groups || []).map((c) => (
              <button key={c.value} type="button" onClick={() => setGroup(c.value)} data-testid={`experiences-filter-${c.value.toLowerCase()}`}
                className={cn("whitespace-nowrap rounded-full border px-4 py-2 text-[13px]", group === c.value ? "border-gold bg-gold/[0.12] text-gold-deep" : "border-[#1a1509]/10 bg-[#ffffff] text-slate-400")}>
                {GROUP_EMOJI[c.value]} {c.label}{data.liked_groups?.includes(c.value) ? " ·" : ""}
              </button>
            ))}
          </div>
          {SECTIONS.map(({ key, title, subtitle }) => data.sections[key]?.length > 0 && (
            <section key={key} data-testid={`experiences-section-${key}`}>
              <SectionTitle title={title} subtitle={subtitle} />
              <div className="-mx-4 flex snap-x gap-4 overflow-x-auto px-4 pb-2 no-scrollbar sm:mx-0 sm:grid sm:grid-cols-2 sm:overflow-visible sm:px-0 xl:grid-cols-4">{data.sections[key].map((e) => <div key={`${key}-${e.experience_id}`} className="w-[78%] shrink-0 snap-start sm:w-auto"><ExperienceCard experience={e} /></div>)}</div>
            </section>
          ))}
          {empty && (
            <div className="rounded-3xl border border-dashed border-gold/40 bg-[#ffffff] p-10 text-center">
              <p className="text-lg font-semibold text-slate-100">Be the first to plan something</p>
              <p className="mt-1 text-sm text-slate-500">Create an experience and invite your connections — or leave it open for people looking for company.</p>
            </div>
          )}
        </>
      )}

      {mine && tab === "mine" && (
        <section>
          {mine.upcoming.length ? (
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">{mine.upcoming.map((e) => <ExperienceCard key={e.experience_id} experience={e} />)}</div>
          ) : <p className="rounded-2xl bg-[#ffffff] p-6 text-sm text-slate-500">You haven’t joined or planned anything yet.</p>}
          {mine.past.length > 0 && (<><h2 className="mb-3 mt-8 text-sm font-bold uppercase tracking-[0.16em] text-slate-500">Past & cancelled</h2>
            <div className="grid gap-4 opacity-80 sm:grid-cols-2 xl:grid-cols-4">{mine.past.map((e) => <ExperienceCard key={e.experience_id} experience={e} />)}</div></>)}
        </section>
      )}

      {invites && tab === "invitations" && (
        invites.items.length ? (
          <ul className="space-y-3" data-testid="experience-invitations">
            {invites.items.map((i) => (
              <li key={i.invitation_id} className="flex flex-wrap items-center gap-4 rounded-3xl border border-[#1a1509]/[0.07] bg-[#ffffff] p-4">
                <div className="h-14 w-14 overflow-hidden rounded-2xl"><PersonPhoto src={i.inviter?.avatar_url} alt={i.inviter?.alexander_id} /></div>
                <div className="min-w-0 flex-1">
                  <p className="font-semibold text-slate-100">{i.inviter?.alexander_id || "Someone"} invited you to {EXPERIENCE_EMOJI[i.experience.category]} {i.experience.title}</p>
                  <p className="text-[13px] text-slate-500">{[i.experience.city_name, i.experience.starts_at && formatDateTime(i.experience.starts_at)].filter(Boolean).join(" · ")}{i.message ? ` — “${i.message}”` : ""}</p>
                </div>
                <button type="button" onClick={() => respond(i.invitation_id, "accept")} data-testid={`invitation-accept-${i.invitation_id}`} className="rounded-full bg-gold px-5 py-2 text-sm font-semibold text-obsidian">Accept</button>
                <button type="button" onClick={() => respond(i.invitation_id, "decline")} className="rounded-full border border-[#1a1509]/10 px-5 py-2 text-sm text-slate-400">Decline</button>
              </li>
            ))}
          </ul>
        ) : <p className="rounded-2xl bg-[#ffffff] p-6 text-sm text-slate-500">No invitations right now.</p>
      )}

      <CreateExperienceDialog open={creating} onOpenChange={setCreating} onCreated={(e) => navigate(`/experiences/${e.experience_id}`)} />
    </div>
  );
}

export function ExperienceDetail() {
  const { experienceId } = useParams();
  const [e, setE] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    try { const { data } = await api.get(`/experiences/${experienceId}`); setE(data); }
    catch (err) { setError(apiMessage(err)); }
  }, [experienceId]);
  useEffect(() => { load(); }, [load]);

  const act = async (action, msg) => {
    setBusy(true);
    try {
      if (action === "accept") await api.post(`/experiences/invitations/${e.invitation_id}/accept`);
      else await api.post(`/experiences/${experienceId}/${action}`);
      toast.success(msg); load();
    } catch (err) { toast.error(apiMessage(err)); } finally { setBusy(false); }
  };

  if (error) return <ErrorState title="Experience unavailable" message={error} />;
  if (!e) return <LoadingScreen message="Opening experience…" />;
  const live = ["OPEN", "FULL"].includes(e.status);

  return (
    <div data-testid="experience-detail-page" className="mx-auto max-w-4xl space-y-6">
      <Link to="/experiences" className="inline-flex items-center gap-1 text-sm text-slate-500"><ArrowLeft className="h-4 w-4" /> Experiences</Link>
      <section className="rounded-[2rem] border border-[#1a1509]/[0.07] bg-[#ffffff] p-6 sm:p-10">
        <div className="flex flex-wrap items-start gap-5">
          <span className="grid h-20 w-20 place-items-center rounded-3xl bg-[#faf7f1] text-4xl">{EXPERIENCE_EMOJI[e.category] || "✨"}</span>
          <div className="min-w-0 flex-1">
            <p className="eyebrow">{e.category_label}{e.visibility !== "PUBLIC" ? ` · ${e.visibility === "CONNECTIONS" ? "Connections" : "Invite only"}` : ""}</p>
            <h1 data-testid="experience-title" className="display mt-2 text-3xl text-slate-100">{e.title}</h1>
            {e.visibility === "PUBLIC" && !["CANCELLED", "REMOVED"].includes(e.status) && (
              <div className="mt-3 max-w-lg" data-testid="experience-share">
                <ShareButtons url={`${window.location.origin}/api/public/share/experience/${e.experience_id}`} title={e.title}
                  text={`${e.title} — join me on Alexanders.life`} testId="experience-share" />
              </div>
            )}
            <div className="mt-3 flex flex-wrap gap-x-5 gap-y-1 text-sm text-slate-400">
              {(e.place_name || e.city_name) && <span className="flex items-center gap-1"><MapPin className="h-4 w-4" />{[e.place_name, e.city_name, e.country_name].filter(Boolean).join(", ")}</span>}
              {e.starts_at && <span className="flex items-center gap-1"><CalendarDays className="h-4 w-4" />{formatDateTime(e.starts_at)}</span>}
              <span className="flex items-center gap-1"><Clock className="h-4 w-4" />{e.duration_minutes} min</span>
              <span className="flex items-center gap-1"><Users className="h-4 w-4" />{e.participant_count}/{e.capacity}</span>
            </div>
          </div>
        </div>
        {e.description && <p className="mt-6 whitespace-pre-line leading-relaxed text-slate-200">{e.description}</p>}
        <div className="mt-8 flex flex-wrap gap-3" data-testid="experience-actions">
          {!live && <span className="rounded-full bg-[#f4efe5] px-4 py-2 text-sm text-slate-500">This experience is {e.status.toLowerCase()}.</span>}
          {live && e.invitation_id && !e.joined && <button type="button" disabled={busy} onClick={() => act("accept", "You're going!")} data-testid="experience-accept" className="rounded-full bg-gold px-6 py-3 text-sm font-semibold text-obsidian">Accept invitation</button>}
          {live && !e.joined && !e.invitation_id && e.status === "OPEN" && e.visibility !== "INVITE_ONLY" && <button type="button" disabled={busy} onClick={() => act("join", "You're going! Say hi to the group.")} data-testid="experience-join" className="rounded-full bg-gold px-6 py-3 text-sm font-semibold text-obsidian">Join experience</button>}
          {live && e.joined && !e.is_host && <button type="button" disabled={busy} onClick={() => act("leave", "You left this experience.")} data-testid="experience-leave" className="rounded-full border border-[#1a1509]/10 px-6 py-3 text-sm text-slate-300">Leave</button>}
          {live && e.is_host && <button type="button" disabled={busy} onClick={() => act("cancel", "Experience cancelled.")} data-testid="experience-cancel" className="rounded-full border border-rose-200 px-6 py-3 text-sm text-rose-700">Cancel experience</button>}
          {!e.is_host && <ReportDialog alexanderId={e.host?.alexander_id} targetType="EXPERIENCE" targetId={e.experience_id} />}
        </div>
      </section>

      {e.joined ? (
        <GroupChat experienceId={e.experience_id} onLeft={live && !e.is_host ? () => act("leave", "You left this experience.") : undefined} />
      ) : (
      <section className="rounded-3xl border border-[#1a1509]/[0.07] bg-[#ffffff] p-6">
        <h2 className="mb-4 text-[13px] font-bold uppercase tracking-[0.16em] text-gold-deep">Who’s going</h2>
        <ul className="grid grid-cols-3 gap-4 sm:grid-cols-6">
          {e.participants.map((p) => (
            <li key={p.alexander_id}>
              <Link to={`/person/${p.alexander_id}`} className="block text-center">
                <div className="aspect-square overflow-hidden rounded-2xl"><PersonPhoto src={p.avatar_url} alt={p.alexander_id} /></div>
                <p className="mt-1.5 truncate text-[12px] font-medium text-slate-200">{p.is_self ? "You" : p.alexander_id}</p>
                {e.host?.alexander_id === p.alexander_id && <p className="text-[10px] font-semibold uppercase tracking-wide text-gold-deep">Host</p>}
              </Link>
            </li>
          ))}
        </ul>
        {e.hidden_participants > 0 && <p className="mt-3 text-[12px] text-slate-500">+ {e.hidden_participants} with private profiles</p>}
        <p className="mt-4 text-[12px] text-slate-500">Join to see the group chat and plan the details together.</p>
      </section>
      )}
    </div>
  );
}

export default Experiences;
