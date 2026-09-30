import { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Eye, Heart } from "lucide-react";
import { toast } from "sonner";
import { api, apiMessage } from "@/lib/api";
import { ErrorState, LoadingScreen } from "@/components/alexander/States";
import { ChipPicker, CompletenessCard, PersonPhoto } from "@/components/people/PeopleUI";
import { PhotoGalleryManager } from "@/components/people/PhotoGallery";
import { PromptsEditor, QuickAnswersEditor, TagInput, TagPicker } from "@/components/people/ProfileDepth";
import { ShareButtons } from "@/components/people/InviteCard";
import { LOOKING_FOR } from "@/constants/people";
import { cn } from "@/lib/utils";

const input = "w-full rounded-2xl border border-[#1a1509]/10 bg-[#ffffff] px-4 py-3 text-sm text-slate-100 outline-none focus:border-gold/60";
const Card = ({ id, title, hint, children, onSave, busy }) => (
  <section id={id} data-testid={`profile-section-${id}`} className="scroll-mt-28 rounded-3xl border border-[#1a1509]/[0.07] bg-[#ffffff] p-5 sm:p-7">
    <div className="mb-5 flex flex-wrap items-start justify-between gap-3">
      <div><h2 className="text-lg font-semibold text-slate-100">{title}</h2>{hint && <p className="mt-0.5 text-sm text-slate-500">{hint}</p>}</div>
      {onSave && (
        <button type="button" onClick={onSave} disabled={busy} data-testid={`profile-save-${id}`}
          className="rounded-full bg-gold px-5 py-2 text-sm font-semibold text-obsidian disabled:opacity-60">{busy ? "Saving…" : "Save"}</button>
      )}
    </div>
    <div className="space-y-4">{children}</div>
  </section>
);
const GENDER_LABELS = { WOMAN: "Woman", MAN: "Man", NON_BINARY: "Non-binary", PREFER_NOT_TO_SAY: "Prefer not to say" };
const INTERESTED_LABELS = { WOMEN: "Women", MEN: "Men", EVERYONE: "Everyone" };
const DATING_VIS = { DATING_MEMBERS: "Members who use dating", CONNECTIONS: "My connections only", HIDDEN: "Hidden (pause dating)" };

export default function MyProfile() {
  const [params] = useSearchParams();
  const [me, setMe] = useState(null);
  const [dating, setDating] = useState(null);
  const [options, setOptions] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState("");

  const load = useCallback(async () => {
    try {
      const [a, b, c] = await Promise.all([api.get("/people/me"), api.get("/dating/profile"), api.get("/people/options")]);
      setMe(a.data); setDating(b.data); setOptions(c.data);
    } catch (err) { setError(apiMessage(err)); }
  }, []);
  useEffect(() => { load(); }, [load]);

  useEffect(() => {
    const section = params.get("section");
    if (me && section) setTimeout(() => document.getElementById(section)?.scrollIntoView({ behavior: "smooth" }), 150);
  }, [me, params]);

  if (error) return <ErrorState message={error} onRetry={load} />;
  if (!me || !dating || !options) return <LoadingScreen message="Opening your profile…" />;

  const set = (k) => (v) => setMe((m) => ({ ...m, [k]: v?.target ? v.target.value : v }));
  const setD = (k) => (v) => setDating((d) => ({ ...d, [k]: v?.target ? (v.target.type === "checkbox" ? v.target.checked : v.target.value) : v }));

  const save = async (key, fields) => {
    setBusy(key);
    try {
      const payload = Object.fromEntries(fields.map((f) => [f, me[f] ?? ""]));
      if (!payload.birth_date) delete payload.birth_date;
      const { data } = await api.patch("/people/me", payload);
      setMe(data);
      toast.success("Profile updated.");
    } catch (err) { toast.error(apiMessage(err)); } finally { setBusy(""); }
  };

  const saveDating = async (overrides = {}) => {
    setBusy("dating");
    try {
      const d = { ...dating, ...overrides };
      const { data } = await api.patch("/dating/profile", {
        enabled: d.enabled, visibility: d.visibility, intent: d.intent || "", gender: d.gender || "",
        show_gender: d.show_gender, interested_in: d.interested_in, age_min: Number(d.age_min) || 18,
        age_max: Number(d.age_max) || 99, ideal_connection: d.ideal_connection || "",
        relationship_preferences: d.relationship_preferences, activities: d.activities,
        conversation_starters: (d.conversation_starters || []).filter(Boolean), boundaries: d.boundaries || "",
      });
      setDating(data);
      toast.success(data.enabled ? "Dating profile saved." : "Dating profile saved (not visible).");
      const fresh = await api.get("/people/me"); setMe(fresh.data);
    } catch (err) { toast.error(apiMessage(err)); } finally { setBusy(""); }
  };

  const starters = [...(dating.conversation_starters || []), "", "", ""].slice(0, 3);

  return (
    <div data-testid="my-profile-page" className="mx-auto max-w-4xl space-y-6">
      <header className="flex flex-wrap items-center gap-5">
        <div className="relative h-28 w-28 overflow-hidden rounded-3xl">
          <PersonPhoto src={me.avatar_url} alt={me.alexander_id} rounded="rounded-3xl" />
        </div>
        <div className="flex-1">
          <p className="eyebrow">My profile</p>
          <h1 className="display mt-1 text-3xl text-slate-100">{me.alexander_id}</h1>
          <p className="mt-1 text-sm text-slate-500">Your Alexander identity is how people know you. Private details are never shown.</p>
        </div>
        <Link to={`/person/${me.alexander_id}`} data-testid="profile-preview-link"
          className="inline-flex items-center gap-2 rounded-full border border-[#1a1509]/10 bg-[#ffffff] px-4 py-2.5 text-sm font-semibold text-slate-200"><Eye className="h-4 w-4" /> See how others see me</Link>
      </header>
      <ProfileShare alexanderId={me.alexander_id} />

      <CompletenessCard completeness={me.completeness} />

      <Card id="photo" title="Photos" hint="Your primary photo plus up to five more. Clear, recent photos build trust.">
        <PhotoGalleryManager onChanged={load} />
        <p className="text-[12px] text-slate-500">Prefer an avatar or want to edit your identity details? <Link to="/profile/identity" className="font-semibold text-gold-deep">Identity & avatar settings</Link></p>
      </Card>

      <Card id="about" title="About me" onSave={() => save("about", ["headline", "intro", "birth_date", "home_city", "home_region", "home_country", "nationality", "languages"])} busy={busy === "about"}>
        <input className={input} placeholder="Headline" value={me.headline || ""} onChange={set("headline")} maxLength={60} data-testid="profile-headline" />
        <textarea className={cn(input, "min-h-[120px]")} placeholder="Introduce yourself" value={me.intro || ""} onChange={set("intro")} maxLength={400} data-testid="profile-intro" />
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          <label className="text-[12px] text-slate-500">Date of birth (private)<input type="date" className={input} value={me.birth_date || ""} onChange={set("birth_date")} data-testid="profile-birth-date" /></label>
          <label className="text-[12px] text-slate-500">City<input className={input} list="profile-city-list" value={me.home_city || ""} onChange={set("home_city")} maxLength={60} data-testid="profile-city" /></label>
          <label className="text-[12px] text-slate-500">State / region<input className={input} list="profile-region-list" value={me.home_region || ""} onChange={set("home_region")} maxLength={60} data-testid="profile-region" /></label>
          <label className="text-[12px] text-slate-500">Country<input className={input} list="profile-country-list" value={me.home_country || ""} onChange={set("home_country")} maxLength={60} data-testid="profile-country" /></label>
          <label className="text-[12px] text-slate-500">Nationality (optional)<input className={input} value={me.nationality || ""} onChange={set("nationality")} maxLength={60} data-testid="profile-nationality" /></label>
        </div>
        <datalist id="profile-country-list">{(options.location_directory || []).map((c) => <option key={c.country} value={c.country} />)}</datalist>
        <datalist id="profile-region-list">{(options.location_directory || []).flatMap((c) => c.regions).map((r) => <option key={r.region} value={r.region} />)}</datalist>
        <datalist id="profile-city-list">{(options.location_directory || []).flatMap((c) => c.regions.flatMap((r) => r.cities)).map((x) => <option key={x} value={x} />)}</datalist>
        <p className="text-[12px] text-slate-500">General location only. We never use or show your precise location; distances are approximate, city to city.</p>
        <div><p className="mb-2 text-[12px] text-slate-500">Languages</p><ChipPicker testId="profile-languages" options={options.languages} value={me.languages} onChange={set("languages")} max={8} /></div>
      </Card>

      <Card id="intent" title="I'm looking for" onSave={() => save("intent", ["looking_for"])} busy={busy === "intent"}>
        <ChipPicker testId="profile-looking-for" options={LOOKING_FOR} value={me.looking_for} onChange={set("looking_for")} />
      </Card>

      <Card id="interests" title="My interests" hint="Pick what you genuinely love — it powers your recommendations." onSave={() => save("interests", ["interests", "travel_interests"])} busy={busy === "interests"}>
        <TagPicker testId="profile-interests" groups={options.interest_groups} value={me.interests || []} onChange={set("interests")} max={options.limits?.interests || 25} />
      </Card>

      <Card id="prompts" title="Profile prompts" hint="Finish 2–5 sentences. They show on your profile and give people something to talk about." onSave={() => save("prompts", ["prompts"])} busy={busy === "prompts"}>
        <PromptsEditor prompts={options.prompts || []} value={me.prompts || []} onChange={set("prompts")} min={options.limits?.prompts_min || 2} max={options.limits?.prompts_max || 5} maxLength={options.limits?.prompt || 200} />
      </Card>

      <Card id="get-to-know" title="Get to know me" hint="A few quick answers — coffee or chai, your comfort movie, your dream destination." onSave={() => save("get-to-know", ["quick_answers"])} busy={busy === "get-to-know"}>
        <QuickAnswersEditor questions={options.quick_questions || []} value={me.quick_answers || []} onChange={set("quick_answers")} max={options.limits?.quick_answers || 6} maxLength={options.limits?.quick_answer || 120} />
      </Card>

      <Card id="places" title="My places" hint="Where you've lived, been and want to go — great for travel friends and conversations." onSave={() => save("places", ["travel_interests", "want_to_visit", "places_visited", "places_lived"])} busy={busy === "places"}>
        <div><p className="mb-2 text-[12px] text-slate-500">Places I want to visit</p><TagInput testId="profile-want-to-visit" value={me.want_to_visit || []} onChange={set("want_to_visit")} placeholder="Japan, Ladakh, Iceland…" /></div>
        <div><p className="mb-2 text-[12px] text-slate-500">Places I've visited</p><TagInput testId="profile-places-visited" value={me.places_visited || []} onChange={set("places_visited")} placeholder="Goa, Dubai, Paris…" /></div>
        <div><p className="mb-2 text-[12px] text-slate-500">Places I've lived</p><TagInput testId="profile-places-lived" value={me.places_lived || []} onChange={set("places_lived")} placeholder="Pune, London…" /></div>
        <div><p className="mb-2 text-[12px] text-slate-500">Travel styles & dream trips</p><TagInput testId="profile-travel" value={(me.travel_interests || []).filter(Boolean)} onChange={set("travel_interests")} placeholder="Backpacking, road trips…" /></div>
      </Card>

      <Card id="lifestyle" title="My personality & lifestyle" onSave={() => save("lifestyle", ["personality", "lifestyle_tags"])} busy={busy === "lifestyle"}>
        <textarea className={cn(input, "min-h-[80px]")} placeholder="How would your friends describe you?" value={me.personality || ""} onChange={set("personality")} maxLength={280} data-testid="profile-personality" />
        <ChipPicker testId="profile-lifestyle" options={options.lifestyle} value={me.lifestyle_tags} onChange={set("lifestyle_tags")} max={8} />
      </Card>

      <Card id="work" title="My work & education" onSave={() => save("work", ["occupation", "education"])} busy={busy === "work"}>
        <div className="grid gap-3 sm:grid-cols-2">
          <input className={input} placeholder="What do you do?" value={me.occupation || ""} onChange={set("occupation")} maxLength={80} data-testid="profile-occupation" />
          <input className={input} placeholder="Where did you study?" value={me.education || ""} onChange={set("education")} maxLength={80} data-testid="profile-education" />
        </div>
      </Card>

      <Card id="dating" title={<span className="flex items-center gap-2"><Heart className="h-5 w-5 text-date-deep" /> Dating profile</span>}
        hint="Opt-in and 18+. Only members who also use dating (or your connections, if you choose) can see it."
        onSave={() => saveDating()} busy={busy === "dating"}>
        <label className="flex items-center justify-between gap-4 rounded-2xl bg-[#faf7f1] px-4 py-3">
          <span><span className="block text-sm font-semibold text-slate-100">Show my dating profile</span><span className="text-[12px] text-slate-500">{dating.enabled ? "You're visible in Date mode." : "You're not visible in Date mode."}</span></span>
          <input type="checkbox" className="h-5 w-5 accent-[#c8a24a]" checked={!!dating.enabled} onChange={setD("enabled")} data-testid="dating-enabled-toggle" />
        </label>
        <div><p className="mb-2 text-[12px] font-semibold text-slate-400">I’m here for</p>
          <ChipPicker testId="dating-intent" single options={options.dating_intents} value={dating.intent ? [dating.intent] : []} onChange={(v) => setD("intent")(v[0] || "")} /></div>
        <div className="grid gap-3 sm:grid-cols-2">
          <label className="text-[12px] text-slate-500">I am
            <select className={input} value={dating.gender || ""} onChange={setD("gender")} data-testid="dating-gender">
              <option value="">Choose…</option>{options.dating_genders.map((g) => <option key={g} value={g}>{GENDER_LABELS[g]}</option>)}
            </select></label>
          <label className="text-[12px] text-slate-500">Who can see my dating profile
            <select className={input} value={dating.visibility} onChange={setD("visibility")} data-testid="dating-visibility">
              {options.dating_visibility.map((v) => <option key={v} value={v}>{DATING_VIS[v]}</option>)}
            </select></label>
        </div>
        <label className="flex items-center gap-2 text-sm text-slate-300"><input type="checkbox" className="accent-[#c8a24a]" checked={!!dating.show_gender} onChange={setD("show_gender")} /> Show my gender on my dating profile</label>
        <div><p className="mb-2 text-[12px] font-semibold text-slate-400">Interested in meeting</p>
          <ChipPicker testId="dating-interested-in" options={options.dating_interested_in.map((v) => ({ value: v, label: INTERESTED_LABELS[v] }))} value={dating.interested_in} onChange={setD("interested_in")} /></div>
        <div className="grid grid-cols-2 gap-3">
          <label className="text-[12px] text-slate-500">Age from<input type="number" min={18} max={100} className={input} value={dating.age_min} onChange={setD("age_min")} data-testid="dating-age-min" /></label>
          <label className="text-[12px] text-slate-500">Age to<input type="number" min={18} max={100} className={input} value={dating.age_max} onChange={setD("age_max")} data-testid="dating-age-max" /></label>
        </div>
        <textarea className={cn(input, "min-h-[70px]")} placeholder="My ideal connection…" value={dating.ideal_connection || ""} onChange={setD("ideal_connection")} maxLength={280} data-testid="dating-ideal" />
        <div><p className="mb-2 text-[12px] font-semibold text-slate-400">Relationship preferences</p>
          <ChipPicker testId="dating-preferences" options={options.relationship_preferences} value={dating.relationship_preferences} onChange={setD("relationship_preferences")} max={6} /></div>
        <label className="block text-[12px] text-slate-500">Activities I’d love to share (comma separated)
          <input className={input} value={(dating.activities || []).join(", ")} onChange={(e) => setD("activities")(e.target.value.split(",").map((s) => s.trimStart()))} data-testid="dating-activities" /></label>
        <div className="space-y-2"><p className="text-[12px] font-semibold text-slate-400">My conversation starters</p>
          {starters.map((s, i) => (
            <input key={i} className={input} placeholder={["Ask me about…", "Two truths and a lie…", "The best trip I've taken…"][i]} value={s}
              onChange={(e) => { const next = [...starters]; next[i] = e.target.value; setD("conversation_starters")(next); }} maxLength={140} data-testid={`dating-starter-${i}`} />
          ))}</div>
        <textarea className={cn(input, "min-h-[60px]")} placeholder="My boundaries (e.g. I like to chat for a while before meeting)" value={dating.boundaries || ""} onChange={setD("boundaries")} maxLength={280} data-testid="dating-boundaries" />
        {!dating.age_confirmed && <p className="rounded-2xl bg-date-pale px-4 py-3 text-sm text-date-deep">Add your date of birth in “About me” before turning on dating.</p>}
      </Card>

      <p className="text-center text-[12px] text-slate-500">Control who sees your age, location, messages and invitations in <Link to="/settings" className="font-semibold text-gold-deep">Privacy settings</Link>.</p>
    </div>
  );
}

/** Share my public profile — only offered when the profile is actually public. */
function ProfileShare({ alexanderId }) {
  const [state, setState] = useState("loading");
  useEffect(() => {
    api.get(`/public/profile/${alexanderId}`).then(() => setState("public")).catch(() => setState("private"));
  }, [alexanderId]);
  if (state === "loading") return null;
  if (state === "private") {
    return <p data-testid="profile-share-unavailable" className="rounded-2xl bg-[#ffffff] px-4 py-3 text-[12px] text-slate-500">Profile sharing is off because your profile isn't public. You can change this in Privacy settings.</p>;
  }
  const url = `${window.location.origin}/api/public/share/profile/${alexanderId}`;
  return (
    <section data-testid="profile-share" className="rounded-3xl border border-gold/25 bg-[#ffffff] p-5">
      <p className="text-sm font-semibold text-slate-100">Share my profile</p>
      <p className="mt-1 text-[12px] text-slate-500">The preview shows your Alexander identity, headline, public interests and public photo — never dating details. Shared profiles are not indexed by search engines.</p>
      <ShareButtons url={url} title={`${alexanderId} on Alexanders.life`} text={`Meet ${alexanderId} on Alexanders.life`} testId="profile-share" className="mt-3" />
    </section>
  );
}
