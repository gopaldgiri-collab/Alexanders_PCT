import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowLeft, ArrowRight, Check, Upload } from "lucide-react";
import { Logo } from "@/components/alexander/Logo";
import { FormError } from "@/components/alexander/FormError";
import { ErrorState, InlineLoader, LoadingScreen } from "@/components/alexander/States";
import { ChipPicker, PersonPhoto } from "@/components/people/PeopleUI";
import { TagPicker } from "@/components/people/ProfileDepth";
import { LOOKING_FOR } from "@/constants/people";
import { api, apiMessage, resolveMedia } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { cn } from "@/lib/utils";

/**
 * People-first onboarding:
 * 1 Create your Alexander → 2 About you → 3 What you're looking for →
 * 4 Interests → 5 Profile → 6 Photo → 7 Discover your first people.
 */
const STEPS = ["Alexander", "About you", "Looking for", "Interests", "Profile", "Photo", "Meet"];
const input = "w-full rounded-2xl border border-[#1a1509]/10 bg-[#ffffff] px-4 py-3 text-[15px] text-slate-100 outline-none transition focus:border-gold/60";

const maxBirthDate = () => {
  const d = new Date();
  d.setFullYear(d.getFullYear() - 18);
  return d.toISOString().slice(0, 10);
};

export default function Onboarding() {
  const navigate = useNavigate();
  const { refresh } = useAuth();
  const started = useRef(false);
  const mounted = useRef(false);
  const editedFields = useRef(new Set());
  const [step, setStep] = useState(0);
  const [identity, setIdentity] = useState(null);
  const [options, setOptions] = useState(null);
  const [optionsLoading, setOptionsLoading] = useState(true);
  const [optionsError, setOptionsError] = useState("");
  const [presets, setPresets] = useState([]);
  const [selected, setSelected] = useState(null);
  const [uploaded, setUploaded] = useState(null);
  const [form, setForm] = useState({ birth_date: "", home_city: "", home_country: "", languages: [],
    looking_for: [], interests: [], headline: "", intro: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [ready, setReady] = useState(false);

  const loadOptions = useCallback(async () => {
    if (mounted.current) {
      setOptionsLoading(true);
      setOptionsError("");
    }
    try {
      const { data } = await api.get("/people/options");
      if (mounted.current) setOptions(data);
    } catch (err) {
      if (mounted.current) setOptionsError(apiMessage(err));
    } finally {
      if (mounted.current) setOptionsLoading(false);
    }
  }, []);

  const boot = useCallback(() => {
    void (async () => {
      try {
        const { data } = await api.post("/onboarding/start");
        if (mounted.current) setIdentity(data.identity);
      } catch (err) {
        if (mounted.current) setError(apiMessage(err));
      } finally {
        if (mounted.current) setReady(true);
      }
    })();

    void (async () => {
      try {
        const { data } = await api.get("/avatar/presets");
        if (!mounted.current) return;
        setPresets(data.presets);
        setSelected(data.presets[0]?.id || null);
      } catch (err) {
        if (mounted.current) setError(apiMessage(err));
      }
    })();

    void (async () => {
      try {
        const { data } = await api.get("/people/me");
        if (!mounted.current) return;
        const profile = {
          birth_date: data.birth_date || "",
          home_city: data.home_city || "",
          home_country: data.home_country || "",
          languages: data.languages || [],
          looking_for: data.looking_for || [],
          interests: data.interests || [],
          headline: data.headline || "",
          intro: data.intro || "",
        };
        setForm((formState) => Object.entries(profile).reduce(
          (next, [field, value]) => editedFields.current.has(field)
            ? next
            : { ...next, [field]: value },
          formState,
        ));
      } catch (err) {
        if (mounted.current) setError(apiMessage(err));
      }
    })();

    void loadOptions();
  }, [loadOptions]);

  useEffect(() => {
    mounted.current = true;
    if (!started.current) {
      started.current = true;
      boot();
    }
    return () => { mounted.current = false; };
  }, [boot]);

  const set = (k) => (v) => {
    editedFields.current.add(k);
    setForm((f) => ({ ...f, [k]: v?.target ? v.target.value : v }));
  };

  const save = async (payload, next) => {
    if (!mounted.current) return;
    setBusy(true);
    setError("");
    try {
      await api.post("/onboarding/people", payload);
      if (mounted.current) setStep(next);
    } catch (err) {
      if (mounted.current) setError(apiMessage(err));
    } finally {
      if (mounted.current) setBusy(false);
    }
  };

  const uploadAvatar = async (file) => {
    if (!file || !mounted.current) return;
    setBusy(true);
    setError("");
    try {
      const data = new FormData();
      data.append("file", file);
      const { data: result } = await api.post("/avatar/upload", data);
      if (!mounted.current) return;
      setUploaded(result);
      setSelected(null);
    } catch (err) {
      if (mounted.current) setError(apiMessage(err, "That image could not be uploaded."));
    } finally {
      if (mounted.current) setBusy(false);
    }
  };

  const finish = async () => {
    if (!mounted.current) return;
    setBusy(true);
    setError("");
    try {
      await api.post("/onboarding/avatar", uploaded ? { media_path: uploaded.media_path } : { preset_id: selected });
      await api.post("/onboarding/complete");
      await refresh();
      if (mounted.current) setStep(6);
    } catch (err) {
      if (mounted.current) setError(apiMessage(err));
    } finally {
      if (mounted.current) setBusy(false);
    }
  };

  if (!ready) return <LoadingScreen message="Creating your Alexander…" />;

  const next = [
    () => setStep(1),
    () => {
      if (!form.birth_date) return setError("Your date of birth is required — Alexanders.life is 18+.");
      return save({ birth_date: form.birth_date, home_city: form.home_city, home_country: form.home_country, languages: form.languages }, 2);
    },
    () => (form.looking_for.length ? save({ looking_for: form.looking_for }, 3) : setError("Choose at least one.")),
    () => (form.interests.length >= 3 ? save({ interests: form.interests }, 4) : setError("Pick at least 3 interests so we can find your people.")),
    () => save({ headline: form.headline, intro: form.intro }, 5),
    finish,
  ][step];

  return (
    <div className="min-h-screen px-4 py-8 sm:px-6">
      <div className="mx-auto max-w-2xl">
        <div className="flex items-center justify-between"><Logo compact={false} /><span className="text-[12px] text-slate-500">18+ only</span></div>

        <ol className="mt-10 flex gap-1.5" aria-label="Onboarding progress">
          {STEPS.map((label, i) => (
            <li key={label} className="flex-1">
              <div className={cn("h-1.5 rounded-full transition-all", i <= step ? "bg-gold" : "bg-[#1a1509]/10")} />
              <p className={cn("mt-2 hidden text-[10px] font-semibold uppercase tracking-[0.14em] sm:block", i === step ? "text-gold-deep" : "text-slate-600")}>{label}</p>
            </li>
          ))}
        </ol>

        <div data-testid={`onboarding-step-${step + 1}`} className="mt-10 rounded-[2rem] border border-[#1a1509]/[0.07] bg-[#ffffff] p-6 shadow-[0_30px_60px_-45px_rgba(26,21,9,0.5)] sm:p-10">
          {step === 0 && (
            <div className="text-center">
              <p className="eyebrow">Step 1 · Create your Alexander</p>
              <h1 className="display mt-3 text-3xl text-slate-100 sm:text-4xl">Meet your people.<br />Find your world.</h1>
              <p className="mx-auto mt-4 max-w-md text-slate-400">This is your identity on Alexanders.life. It’s how people will know you — your personal details stay private.</p>
              <p data-testid="onboarding-alexander-id" className="mt-8 inline-block rounded-full border border-gold/40 bg-gold/[0.08] px-6 py-3 text-xl font-semibold tracking-wide text-gold-deep">
                {identity?.alexander_id}
              </p>
              <p className="mt-3 text-[12px] text-slate-500">“This is me in Alexanders.life.”</p>
            </div>
          )}

          {step === 1 && (
            <div className="space-y-5">
              <div><p className="eyebrow">Step 2</p><h2 className="display mt-2 text-2xl text-slate-100">Tell us about yourself</h2>
                <p className="mt-1 text-sm text-slate-500">Only your age and general city are ever shown — and you control both.</p></div>
              <label className="block text-sm font-medium text-slate-300">Date of birth
                <input type="date" max={maxBirthDate()} className={cn(input, "mt-1.5")} value={form.birth_date} onChange={set("birth_date")} data-testid="onboarding-birth-date" required />
              </label>
              <div className="grid gap-4 sm:grid-cols-2">
                <label className="block text-sm font-medium text-slate-300">City<input className={cn(input, "mt-1.5")} placeholder="e.g. Pune" value={form.home_city} onChange={set("home_city")} maxLength={60} data-testid="onboarding-city" /></label>
                <label className="block text-sm font-medium text-slate-300">Country<input className={cn(input, "mt-1.5")} placeholder="e.g. India" value={form.home_country} onChange={set("home_country")} maxLength={60} data-testid="onboarding-country" /></label>
              </div>
              <div><p className="mb-2 text-sm font-medium text-slate-300">Languages</p>
                <ChipPicker testId="onboarding-languages" options={options?.languages || []} value={form.languages} onChange={set("languages")} max={8} /></div>
            </div>
          )}

          {step === 2 && (
            <div className="space-y-5">
              <div><p className="eyebrow">Step 3</p><h2 className="display mt-2 text-2xl text-slate-100">What are you looking for?</h2>
                <p className="mt-1 text-sm text-slate-500">Choose as many as you like. You can change this any time.</p></div>
              <div className="grid gap-3 sm:grid-cols-2">
                {LOOKING_FOR.map((o) => {
                  const on = form.looking_for.includes(o.value);
                  return (
                    <button type="button" key={o.value} data-testid={`onboarding-looking-${o.value.toLowerCase()}`}
                      onClick={() => set("looking_for")(on ? form.looking_for.filter((x) => x !== o.value) : [...form.looking_for, o.value])}
                      className={cn("flex items-center gap-3 rounded-2xl border px-4 py-4 text-left transition", on ? "border-gold bg-gold/[0.1]" : "border-[#1a1509]/10 hover:border-gold/40")}>
                      <span className="text-2xl">{o.emoji}</span>
                      <span className="flex-1 font-semibold text-slate-100">{o.label}</span>
                      {on && <Check className="h-5 w-5 text-gold-deep" />}
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {step === 3 && (
            <div className="space-y-5">
              <div><p className="eyebrow">Step 4</p><h2 className="display mt-2 text-2xl text-slate-100">Choose your interests</h2>
                <p className="mt-1 text-sm text-slate-500">Pick at least 3 — this is how we introduce you to people you’ll click with.</p></div>
              {optionsLoading ? <InlineLoader label="Loading interests…" />
                : optionsError ? <ErrorState title="Interests unavailable" message={optionsError} onRetry={loadOptions} testId="onboarding-interests-error" />
                  : options && <TagPicker testId="onboarding-interests" groups={options.interest_groups} value={form.interests} onChange={set("interests")} max={options.limits?.interests || 25} />}
            </div>
          )}

          {step === 4 && (
            <div className="space-y-5">
              <div><p className="eyebrow">Step 5</p><h2 className="display mt-2 text-2xl text-slate-100">Create your profile</h2>
                <p className="mt-1 text-sm text-slate-500">A few honest words go a long way.</p></div>
              <label className="block text-sm font-medium text-slate-300">Headline
                <input className={cn(input, "mt-1.5")} placeholder="Designer, coffee snob, weekend hiker" value={form.headline} onChange={set("headline")} maxLength={60} data-testid="onboarding-headline" /></label>
              <label className="block text-sm font-medium text-slate-300">About me
                <textarea className={cn(input, "mt-1.5 min-h-[130px]")} placeholder="What makes you, you? What would a perfect weekend look like?" value={form.intro} onChange={set("intro")} maxLength={400} data-testid="onboarding-intro" /></label>
            </div>
          )}

          {step === 5 && (
            <div className="space-y-5">
              <div><p className="eyebrow">Step 6</p><h2 className="display mt-2 text-2xl text-slate-100">Add a photo</h2>
                <p className="mt-1 text-sm text-slate-500">Profiles with a real photo get far more genuine connections. You can also start with an avatar.</p></div>
              <label data-testid="onboarding-photo-upload" className="flex cursor-pointer items-center gap-4 rounded-2xl border border-dashed border-gold/50 p-4 hover:bg-gold/[0.05]">
                <div className="h-20 w-20 overflow-hidden rounded-2xl">
                  {uploaded ? <img src={resolveMedia(uploaded.image_url || `/api/media/${uploaded.media_path}`)} alt="Your upload" className="h-full w-full object-cover" /> : <div className="grid h-full w-full place-items-center bg-[#faf7f1] text-gold-deep"><Upload className="h-6 w-6" /></div>}
                </div>
                <div><p className="font-semibold text-slate-100">{uploaded ? "Photo ready" : "Upload a photo"}</p><p className="text-[12px] text-slate-500">JPG, PNG or WebP · up to 2 MB</p></div>
                <input type="file" accept="image/png,image/jpeg,image/webp" className="hidden" onChange={(e) => uploadAvatar(e.target.files?.[0])} />
              </label>
              <p className="eyebrow">Or choose an avatar</p>
              <div className="grid grid-cols-4 gap-3">
                {presets.map((p) => (
                  <button type="button" key={p.id} onClick={() => { setSelected(p.id); setUploaded(null); }} data-testid={`onboarding-preset-${p.id}`}
                    className={cn("aspect-square overflow-hidden rounded-2xl border-2", selected === p.id && !uploaded ? "border-gold" : "border-transparent")}>
                    <PersonPhoto src={p.url} alt={p.name} />
                  </button>
                ))}
              </div>
            </div>
          )}

          {step === 6 && (
            <div className="text-center">
              <p className="eyebrow">Step 7 · You’re in</p>
              <h2 className="display mt-3 text-3xl text-slate-100">Your people are out there.</h2>
              <p className="mx-auto mt-3 max-w-md text-slate-400">Let’s discover your first people — based on your interests and what you’re looking for.</p>
              <button type="button" onClick={() => navigate("/discover", { replace: true })} data-testid="onboarding-discover"
                className="mt-8 inline-flex items-center gap-2 rounded-full bg-gold px-8 py-3.5 text-sm font-semibold text-obsidian">
                Discover people <ArrowRight className="h-4 w-4" />
              </button>
            </div>
          )}

          <FormError message={error} />

          {step < 6 && (
            <div className="mt-8 flex items-center justify-between gap-3">
              {step > 0 ? (
                <button type="button" onClick={() => { setError(""); setStep(step - 1); }} className="inline-flex items-center gap-1 text-sm text-slate-500"><ArrowLeft className="h-4 w-4" /> Back</button>
              ) : <span />}
              <button type="button" onClick={next} disabled={busy} data-testid="onboarding-next"
                className="inline-flex items-center gap-2 rounded-full bg-gold px-7 py-3 text-sm font-semibold text-obsidian disabled:opacity-60">
                {busy ? "Saving…" : step === 5 ? "Finish & meet people" : step === 0 ? "Let's begin" : "Continue"} <ArrowRight className="h-4 w-4" />
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
