import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  Ban, Briefcase, CalendarPlus, Flag, GraduationCap, Heart, Languages, MapPin, MessageCircle,
  ShieldCheck, Sparkles,
} from "lucide-react";
import { toast } from "sonner";
import { api, apiMessage } from "@/lib/api";
import { ErrorState, LoadingScreen } from "@/components/alexander/States";
import { ReportDialog } from "@/components/alexander/ReportDialog";
import {
  Chip, CompletenessCard, ConnectButton, DemoTag, InterestButton, PersonPhoto, usePersonActions,
} from "@/components/people/PeopleUI";
import { CreateExperienceDialog, DateIdeas, ExperienceCard, InviteToExperienceDialog, ideaPrefill } from "@/components/people/ExperienceUI";
import { JourneyRail } from "@/components/people/JourneyRail";
import { InCommon, PromptCards, QuickAnswerList } from "@/components/people/ProfileDepth";
import { resolveMedia } from "@/lib/api";
import { lookingForEmoji } from "@/constants/people";

const Block = ({ title, children, testId }) => (
  <section data-testid={testId} className="rounded-3xl border border-[#1a1509]/[0.07] bg-[#ffffff] p-5 sm:p-6">
    <h2 className="mb-3 text-[13px] font-bold uppercase tracking-[0.16em] text-gold-deep">{title}</h2>
    {children}
  </section>
);

export default function PersonProfile() {
  const { alexanderId } = useParams();
  const navigate = useNavigate();
  const [p, setP] = useState(null);
  const [error, setError] = useState("");
  const [inviting, setInviting] = useState(false);
  const [photoIndex, setPhotoIndex] = useState(0);
  const [prefill, setPrefill] = useState(null);

  const load = useCallback(async () => {
    setError("");
    try {
      const { data } = await api.get(`/people/${alexanderId}`);
      setP(data);
    } catch (err) { setError(apiMessage(err, "This profile is not available.")); }
  }, [alexanderId]);
  useEffect(() => { load(); }, [load]);

  const actions = usePersonActions(p, () => load());

  if (error) return <ErrorState title="Profile unavailable" message={error} onRetry={load} />;
  if (!p) return <LoadingScreen message="Opening profile…" />;

  const people = p.people || {};
  const gallery = [p.avatar_url, ...(p.photos || [])].filter((u, i, arr) => u && arr.findIndex((x) => resolveMedia(x) === resolveMedia(u)) === i);
  const isSelf = p.is_self;
  const hidden = p.private || p.limited;
  const c = p.compatibility;
  const block = async () => {
    try {
      await api.post("/social/blocks", { alexander_id: alexanderId });
      toast.success(`${alexanderId} is blocked. They can no longer find or contact you.`);
      navigate("/discover");
    } catch (err) { toast.error(apiMessage(err)); }
  };

  return (
    <div data-testid="person-profile-page" className="mx-auto max-w-6xl space-y-6">
      {isSelf && <CompletenessCard completeness={p.completeness} />}
      <section className="grid gap-6 lg:grid-cols-[minmax(0,420px)_1fr]">
        <div data-testid="person-gallery">
          <div className="relative aspect-[4/5] overflow-hidden rounded-[2rem] shadow-[0_40px_80px_-50px_rgba(26,21,9,0.6)]">
            <PersonPhoto src={gallery[photoIndex] || p.avatar_url} alt={p.alexander_id} rounded="rounded-[2rem]" />
            {p.presence === "ONLINE" && <span className="absolute right-4 top-4 rounded-full bg-emerald-500 px-2.5 py-1 text-[11px] font-semibold text-[#ffffff]">Online</span>}
            {gallery.length > 1 && (
              <div className="absolute inset-x-0 top-3 flex justify-center gap-1.5 px-6">
                {gallery.map((_, i) => <span key={i} className={`h-1 flex-1 rounded-full ${i === photoIndex ? "bg-[#ffffff]" : "bg-[#ffffff]/40"}`} />)}
              </div>
            )}
          </div>
          {gallery.length > 1 && (
            <div className="mt-3 flex gap-2 overflow-x-auto">
              {gallery.map((url, i) => (
                <button key={url} type="button" onClick={() => setPhotoIndex(i)} aria-label={`Photo ${i + 1}`} data-testid={`person-gallery-thumb-${i}`}
                  className={`h-16 w-14 shrink-0 overflow-hidden rounded-xl border-2 ${i === photoIndex ? "border-gold" : "border-transparent opacity-80"}`}>
                  <img src={resolveMedia(url)} alt="" className="h-full w-full object-cover" loading="lazy" />
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="flex flex-col gap-5">
          <div>
            <p className="eyebrow">This is {isSelf ? "you" : "them"} on Alexanders.life</p>
            <h1 data-testid="person-name" className="display mt-2 flex flex-wrap items-center gap-2 text-3xl text-slate-100 sm:text-4xl">
              {p.alexander_id}{people.age ? <span className="font-normal text-slate-400">, {people.age}</span> : null}
              {p.verified?.length > 0 && <ShieldCheck className="h-6 w-6 text-gold" aria-label="Verified" />}
            </h1>
            <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-sm text-slate-400">
              {people.location && <span className="flex items-center gap-1"><MapPin className="h-4 w-4" />{people.location}{people.region && !people.location.includes(people.region) ? ` · ${people.region}` : ""}{p.distance_band ? ` · ${p.distance_band}` : ""}</span>}
              {p.location?.city && <span className="flex items-center gap-1"><Sparkles className="h-4 w-4" />In Alexander: {p.location.city}</span>}
              {people.occupation && <span className="flex items-center gap-1"><Briefcase className="h-4 w-4" />{people.occupation}</span>}
            </div>
            {people.headline && <p className="mt-4 text-lg text-slate-200">{people.headline}</p>}
          </div>

          {p.is_demo && (
            <p data-testid="person-demo-note" className="flex items-center gap-2 rounded-2xl bg-[#f4efe5] px-4 py-3 text-[13px] text-slate-400">
              <DemoTag className="border border-[#1a1509]/10" />
              This is a demo profile to help you explore Alexanders.life. Connecting and messaging are turned off.
            </p>
          )}
          {!isSelf && (
            <div className="flex flex-wrap items-center gap-2" data-testid="person-actions">
              <ConnectButton person={p} actions={actions} className="flex-none" />
              {p.dating && !p.is_demo && <InterestButton person={p} actions={actions} />}
              {p.relationship?.can_message && p.relationship?.connection_status !== "ACCEPTED" && (
                <button type="button" onClick={actions.message} className="inline-flex items-center gap-1.5 rounded-full border border-[#1a1509]/10 px-4 py-2.5 text-[13px] font-semibold text-slate-200">
                  <MessageCircle className="h-4 w-4" /> Message
                </button>
              )}
              {!p.is_demo && <button type="button" onClick={() => setInviting(true)} data-testid="person-invite-experience"
                className="inline-flex items-center gap-1.5 rounded-full border border-gold/40 bg-gold/[0.08] px-4 py-2.5 text-[13px] font-semibold text-gold-deep">
                <CalendarPlus className="h-4 w-4" /> Do something together
              </button>}
              <ReportDialog alexanderId={p.alexander_id}
                trigger={<button type="button" data-testid="person-report" className="grid h-10 w-10 place-items-center rounded-full border border-[#1a1509]/10 text-slate-500" title="Report"><Flag className="h-4 w-4" /></button>} />
              <button type="button" onClick={block} data-testid="person-block" title="Block" className="grid h-10 w-10 place-items-center rounded-full border border-[#1a1509]/10 text-slate-500"><Ban className="h-4 w-4" /></button>
            </div>
          )}
          {isSelf && (
            <div className="flex flex-wrap gap-2">
              <Link to="/profile" className="rounded-full bg-gold px-5 py-2.5 text-sm font-semibold text-obsidian">Edit my profile</Link>
              <Link to="/settings" className="rounded-full border border-[#1a1509]/10 px-5 py-2.5 text-sm text-slate-300">Privacy</Link>
            </div>
          )}

          {c && (c.reasons?.length > 0 || c.common_interests?.length > 0) && (
            <div data-testid="person-compatibility" className="rounded-3xl bg-gradient-to-br from-[#f7f0e0] to-[#ffffff] p-5">
              <p className="flex items-center gap-2 text-sm font-semibold text-gold-deep"><Sparkles className="h-4 w-4" /> {c.label || "What you share"}</p>
              <ul className="mt-2 space-y-1 text-sm text-slate-300">{c.reasons.map((r) => <li key={r}>• {r}</li>)}</ul>
              {(p.starters_explained?.length > 0 || p.conversation_starters?.length > 0) && (
                <div className="mt-4">
                  <p className="text-[12px] font-semibold text-slate-400">Start a conversation</p>
                  <div className="mt-2 flex flex-col gap-2 sm:flex-row sm:flex-wrap">
                    {(p.starters_explained?.length ? p.starters_explained : p.conversation_starters.map((t) => ({ text: t }))).slice(0, 3).map((st) => {
                      const canChat = !p.is_demo && p.relationship?.can_message;
                      const Tag = canChat ? "button" : "div";
                      return (
                        <Tag key={st.text} type={canChat ? "button" : undefined} onClick={canChat ? () => navigate(`/messages?citizen=${p.alexander_id}&starter=${encodeURIComponent(st.text)}`) : undefined}
                          className={`rounded-2xl border border-gold/30 bg-[#ffffff] px-3 py-2 text-left text-[12px] text-slate-200 ${canChat ? "hover:border-gold" : ""}`} data-testid="person-starter">
                          “{st.text}”{st.because && <span className="mt-0.5 block text-[11px] text-slate-500">{st.because}</span>}
                        </Tag>
                      );
                    })}
                  </div>
                  {!p.relationship?.can_message && !p.is_demo && <p className="mt-2 text-[11px] text-slate-500">Connect first — then use these to break the ice.</p>}
                </div>
              )}
            </div>
          )}
        </div>
      </section>

      {hidden ? (
        <Block title="Profile">
          <p className="text-slate-400">{p.private ? "This profile is private." : `${p.alexander_id} shares more with their connections.`}</p>
        </Block>
      ) : (
        <div className="grid gap-6 lg:grid-cols-2">
          {!isSelf && c?.in_common?.length > 0 && <InCommon items={c.in_common} className="lg:col-span-2" testId="person-in-common" />}
          {people.prompts?.length > 0 && <div className="lg:col-span-2"><PromptCards prompts={people.prompts} /></div>}
          {(people.quick_answers?.length > 0 || p.daily_answer) && (
            <Block title="Get to know me" testId="person-get-to-know">
              <QuickAnswerList items={[...(people.quick_answers || []), ...(p.daily_answer ? [{ key: "DAILY", question: `${p.daily_answer.question} (this week)`, answer: p.daily_answer.answer }] : [])]} />
            </Block>
          )}
          {people.intro && <Block title="About me" testId="person-about"><p className="whitespace-pre-line leading-relaxed text-slate-200">{people.intro}</p></Block>}
          {people.interests?.length > 0 && (
            <Block title="I'm interested in" testId="person-interests">
              <div className="flex flex-wrap gap-2">{people.interests.map((i) => <Chip key={i} active={c?.common_interests?.includes(i)}>{i}</Chip>)}</div>
            </Block>
          )}
          {(people.looking_for?.length > 0 || p.dating) && (
            <Block title="I'm looking for" testId="person-looking-for">
              <div className="flex flex-wrap gap-2">
                {p.dating?.intent_label && <Chip active>❤️ {p.dating.intent_label}</Chip>}
                {people.looking_for?.map((v, i) => <Chip key={v}>{lookingForEmoji(v)} {people.looking_for_labels[i]}</Chip>)}
              </div>
            </Block>
          )}
          {(people.personality || people.lifestyle_tags?.length > 0) && (
            <Block title="My personality & lifestyle" testId="person-lifestyle">
              {people.personality && <p className="mb-3 text-slate-200">{people.personality}</p>}
              <div className="flex flex-wrap gap-2">{people.lifestyle_tags?.map((t) => <Chip key={t}>{t}</Chip>)}</div>
            </Block>
          )}
          {p.dating && (p.dating.ideal_connection || p.dating.relationship_preferences?.length > 0 || p.dating.boundaries) && (
            <Block title="Dating" testId="person-dating">
              {p.dating.ideal_connection && <p className="text-slate-200"><span className="font-semibold">My ideal connection: </span>{p.dating.ideal_connection}</p>}
              {p.dating.relationship_preferences?.length > 0 && <div className="mt-3 flex flex-wrap gap-2">{p.dating.relationship_preferences.map((x) => <Chip key={x}>{x}</Chip>)}</div>}
              {p.dating.activities?.length > 0 && <p className="mt-3 text-sm text-slate-400">Let’s: {p.dating.activities.join(" · ")}</p>}
              {p.dating.boundaries && <p className="mt-3 rounded-2xl bg-[#faf7f1] px-4 py-3 text-sm text-slate-300"><Heart className="mr-1 inline h-4 w-4 text-date-deep" />My boundaries: {p.dating.boundaries}</p>}
            </Block>
          )}
          {(people.languages?.length > 0 || people.education || people.travel_interests?.length > 0 || people.places_visited?.length > 0 || people.want_to_visit?.length > 0) && (
            <Block title="My world" testId="person-world">
              <div className="space-y-2 text-sm text-slate-300">
                {people.languages?.length > 0 && <p className="flex items-center gap-2"><Languages className="h-4 w-4 text-gold-deep" />{people.languages.join(", ")}</p>}
                {people.education && <p className="flex items-center gap-2"><GraduationCap className="h-4 w-4 text-gold-deep" />{people.education}</p>}
                {people.travel_interests?.length > 0 && <p>✈️ Dreaming of {people.travel_interests.join(", ")}</p>}
                {people.want_to_visit?.length > 0 && <p>🧭 Wants to visit {people.want_to_visit.join(", ")}</p>}
                {people.places_visited?.length > 0 && <p>📍 Has been to {people.places_visited.join(", ")}</p>}
                {people.places_lived?.length > 0 && <p>🏠 Has lived in {people.places_lived.join(", ")}</p>}
                {people.nationality && <p>🌐 {people.nationality}</p>}
                {p.lifestyle?.cities_visited > 0 && <p>🌆 Explored {p.lifestyle.cities_visited} cities in Alexander</p>}
                {p.home && !p.home.private && p.home.name && <p>🏡 Lives at {p.home.name}{p.home.city ? `, ${p.home.city}` : ""}</p>}
              </div>
            </Block>
          )}
          {p.career && (p.career.title || p.career.skills?.length > 0) && (
            <Block title="My work" testId="person-work">
              <p className="text-slate-200">{p.career.title || "Working in Alexander"}</p>
              {p.career.skills?.length > 0 && <div className="mt-3 flex flex-wrap gap-2">{p.career.skills.slice(0, 6).map((s) => <Chip key={s.skill_code || s.name}>{s.name || s.skill_code}</Chip>)}</div>}
            </Block>
          )}
          {p.visited_locations?.length > 0 && (
            <Block title="My places" testId="person-places">
              <div className="flex flex-wrap gap-2">{p.visited_locations.slice(0, 10).map((v) => <Chip key={`${v.city}-${v.country}`}>{v.city}</Chip>)}</div>
            </Block>
          )}
        </div>
      )}

      {!isSelf && !hidden && <JourneyRail journey={p.journey} relationship={p.relationship} alexanderId={p.alexander_id} />}

      {!isSelf && !hidden && (
        <DateIdeas alexanderId={p.alexander_id} onPick={(idea) => setPrefill(ideaPrefill(idea))} />
      )}

      {p.experiences?.length > 0 && (
        <section data-testid="person-experiences">
          <h2 className="mb-4 text-xl font-semibold text-slate-100">My experiences</h2>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">{p.experiences.map((e) => <ExperienceCard key={e.experience_id} experience={e} />)}</div>
        </section>
      )}

      {!hidden && (
        <Link to={`/citizen/${p.alexander_id}/life`} data-testid="person-digital-life-link"
          className="block rounded-3xl border border-dashed border-gold/40 bg-[#ffffff] p-5 text-center text-sm font-semibold text-gold-deep hover:bg-gold/[0.05]">
          See {isSelf ? "my" : "their"} digital life — homes, travels, businesses & creations →
        </Link>
      )}

      {!isSelf && <InviteToExperienceDialog open={inviting} onOpenChange={setInviting} alexanderId={p.alexander_id} />}
      {!isSelf && <CreateExperienceDialog open={!!prefill} onOpenChange={(v) => !v && setPrefill(null)} inviteAlexanderId={p.alexander_id} prefill={prefill} onCreated={load} />}
    </div>
  );
}
