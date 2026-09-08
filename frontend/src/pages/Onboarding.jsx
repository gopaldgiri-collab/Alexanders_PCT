import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowRight, Check, Upload } from "lucide-react";
import { Logo } from "@/components/alexander/Logo";
import { AvatarOrb } from "@/components/alexander/AvatarOrb";
import { AlexBalance } from "@/components/alexander/AlexBalance";
import { FormError } from "@/components/alexander/FormError";
import { LoadingScreen } from "@/components/alexander/States";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { api, apiMessage, resolveMedia } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { cn } from "@/lib/utils";

const STEPS = ["Identity", "Profile", "Avatar", "Initialize"];

export default function Onboarding() {
  const navigate = useNavigate();
  const { refresh } = useAuth();
  const started = useRef(false);
  const [step, setStep] = useState(0);
  const [identity, setIdentity] = useState(null);
  const [presets, setPresets] = useState([]);
  const [selected, setSelected] = useState(null);
  const [uploaded, setUploaded] = useState(null);
  const [tagline, setTagline] = useState("");
  const [country, setCountry] = useState("");
  const [wallet, setWallet] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [ready, setReady] = useState(false);

  const boot = useCallback(async () => {
    try {
      const [{ data: start }, { data: presetData }] = await Promise.all([
        api.post("/onboarding/start"),
        api.get("/avatar/presets"),
      ]);
      setIdentity(start.identity);
      setPresets(presetData.presets);
      setSelected(presetData.presets[0]?.id || null);
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setReady(true);
    }
  }, []);

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    boot();
  }, [boot]);

  const saveProfile = async () => {
    setBusy(true);
    setError("");
    try {
      await api.post("/onboarding/profile", { tagline, country });
      setStep(2);
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const uploadAvatar = async (file) => {
    if (!file) return;
    setBusy(true);
    setError("");
    try {
      const form = new FormData();
      form.append("file", file);
      const { data } = await api.post("/avatar/upload", form);
      setUploaded(data);
      setSelected(null);
    } catch (err) {
      setError(apiMessage(err, "That image could not be uploaded."));
    } finally {
      setBusy(false);
    }
  };

  const saveAvatar = async () => {
    setBusy(true);
    setError("");
    try {
      await api.post("/onboarding/avatar", uploaded
        ? { media_path: uploaded.media_path }
        : { preset_id: selected });
      setStep(3);
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const complete = async () => {
    setBusy(true);
    setError("");
    try {
      const { data } = await api.post("/onboarding/complete");
      setWallet(data.wallet);
      await refresh();
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setBusy(false);
    }
  };

  if (!ready) return <LoadingScreen message="Opening the gates…" />;

  return (
    <div className="min-h-screen px-4 py-10 sm:px-8 lg:px-16">
      <Logo />
      <div className="mx-auto mt-12 max-w-3xl">
        <ol className="mb-10 flex flex-wrap items-center gap-4" data-testid="onboarding-stepper">
          {STEPS.map((label, index) => (
            <li key={label} className="flex items-center gap-3">
              <span className={cn(
                "mono grid h-7 w-7 place-items-center rounded-full border text-[11px]",
                index < step ? "border-gold/50 text-gold-light" : index === step ? "border-gold bg-gold text-obsidian" : "border-white/10 text-slate-600"
              )}>
                {index < step ? <Check className="h-3 w-3" /> : index + 1}
              </span>
              <span className={cn("text-xs uppercase tracking-[0.2em]", index === step ? "text-slate-100" : "text-slate-600")}>
                {label}
              </span>
              {index < STEPS.length - 1 && <span className="hidden h-px w-8 bg-white/10 sm:block" />}
            </li>
          ))}
        </ol>

        <div className="glass-panel rounded-lg p-6 sm:p-10 animate-rise">
          {step === 0 && (
            <div data-testid="onboarding-identity-step">
              <p className="eyebrow mb-4">Step one · Your identity</p>
              <h1 className="display text-3xl text-slate-100 sm:text-4xl">Alexander has named you.</h1>
              <p className="mt-4 max-w-xl text-sm leading-relaxed text-slate-400">
                This identity is unique, permanent and anonymous. Your real name and email will never appear
                beside it in the world.
              </p>
              <p data-testid="onboarding-alexander-id" className="mono mt-8 text-3xl text-gold-light">
                {identity?.alexander_id || "—"}
              </p>
              <Button onClick={() => setStep(1)} data-testid="onboarding-identity-continue"
                className="mt-10 h-11 rounded-full bg-gold px-8 text-obsidian hover:bg-gold-light active:scale-95">
                Continue <ArrowRight className="ml-2 h-4 w-4" />
              </Button>
            </div>
          )}

          {step === 1 && (
            <div data-testid="onboarding-profile-step">
              <p className="eyebrow mb-4">Step two · Public profile</p>
              <h1 className="display text-2xl text-slate-100 sm:text-3xl">Say something for the world.</h1>
              <div className="mt-8 space-y-5">
                <div className="space-y-2">
                  <Label htmlFor="tagline" className="text-xs uppercase tracking-[0.18em] text-slate-400">Tagline (optional)</Label>
                  <Textarea id="tagline" maxLength={140} data-testid="onboarding-tagline-input"
                    value={tagline} onChange={(e) => setTagline(e.target.value)}
                    placeholder="Builder of quiet empires."
                    className="min-h-[90px] border-white/10 bg-white/[0.03] text-slate-100" />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="country" className="text-xs uppercase tracking-[0.18em] text-slate-400">Region (optional)</Label>
                  <Input id="country" maxLength={56} data-testid="onboarding-country-input"
                    value={country} onChange={(e) => setCountry(e.target.value)}
                    placeholder="Global"
                    className="h-11 border-white/10 bg-white/[0.03] text-slate-100" />
                </div>
              </div>
              <FormError message={error} testId="onboarding-error" />
              <Button onClick={saveProfile} disabled={busy} data-testid="onboarding-profile-continue"
                className="mt-8 h-11 rounded-full bg-gold px-8 text-obsidian hover:bg-gold-light active:scale-95">
                {busy ? "Saving…" : "Continue"}
              </Button>
            </div>
          )}

          {step === 2 && (
            <div data-testid="onboarding-avatar-step">
              <p className="eyebrow mb-4">Step three · Avatar</p>
              <h1 className="display text-2xl text-slate-100 sm:text-3xl">Choose your appearance.</h1>
              <div className="mt-8 grid grid-cols-2 gap-4 sm:grid-cols-4">
                {presets.map((preset) => (
                  <button key={preset.id} type="button" data-testid={`onboarding-preset-${preset.id}`}
                    onClick={() => { setSelected(preset.id); setUploaded(null); }}
                    aria-pressed={selected === preset.id}
                    className={cn(
                      "group overflow-hidden rounded-lg border p-2 transition-all",
                      selected === preset.id ? "border-gold/60" : "border-white/10 hover:border-gold/30"
                    )}>
                    <img src={preset.url} alt={preset.name} className="h-24 w-full rounded object-cover" />
                    <span className="mt-2 block text-xs text-slate-400">{preset.name}</span>
                  </button>
                ))}
              </div>

              <div className="mt-8 flex flex-wrap items-center gap-6">
                <label data-testid="onboarding-upload-label"
                  className="flex cursor-pointer items-center gap-2 rounded-full border border-white/15 px-5 py-2.5 text-sm text-slate-300 transition-colors hover:border-gold/40 hover:text-gold-light">
                  <Upload className="h-4 w-4" />
                  Upload your own
                  <input type="file" accept="image/png,image/jpeg,image/webp" className="hidden"
                    data-testid="onboarding-upload-input"
                    onChange={(e) => uploadAvatar(e.target.files?.[0])} />
                </label>
                {uploaded && (
                  <div className="flex items-center gap-3" data-testid="onboarding-uploaded-preview">
                    <AvatarOrb src={resolveMedia(uploaded.url)} size="md" testId="onboarding-uploaded-avatar" />
                    <span className="text-xs text-slate-400">Custom image selected</span>
                  </div>
                )}
              </div>

              <FormError message={error} testId="onboarding-avatar-error" />
              <Button onClick={saveAvatar} disabled={busy || (!selected && !uploaded)} data-testid="onboarding-avatar-continue"
                className="mt-8 h-11 rounded-full bg-gold px-8 text-obsidian hover:bg-gold-light active:scale-95">
                {busy ? "Saving…" : "Continue"}
              </Button>
            </div>
          )}

          {step === 3 && (
            <div data-testid="onboarding-initialize-step">
              <p className="eyebrow mb-4">Step four · Initialize</p>
              <h1 className="display text-2xl text-slate-100 sm:text-3xl">
                {wallet ? "Your account is live." : "Initialize your account."}
              </h1>
              <p className="mt-4 max-w-xl text-sm leading-relaxed text-slate-400">
                Alexander will create your wallet and issue your one-time founding allocation. This happens
                once and once only.
              </p>

              {wallet ? (
                <div className="mt-8" data-testid="onboarding-wallet-summary">
                  <p className="eyebrow mb-3">Wallet balance</p>
                  <AlexBalance balance={wallet.balance} currency={wallet.currency} size="lg" testId="onboarding-alex-balance" />
                  <Button onClick={() => navigate("/dashboard", { replace: true })} data-testid="onboarding-enter-button"
                    className="mt-10 h-11 rounded-full bg-gold px-8 text-obsidian hover:bg-gold-light active:scale-95">
                    Enter Alexander <ArrowRight className="ml-2 h-4 w-4" />
                  </Button>
                </div>
              ) : (
                <>
                  <FormError message={error} testId="onboarding-complete-error" />
                  <Button onClick={complete} disabled={busy} data-testid="onboarding-complete-button"
                    className="mt-8 h-11 rounded-full bg-gold px-8 text-obsidian hover:bg-gold-light active:scale-95">
                    {busy ? "Initializing…" : "Initialize account"}
                  </Button>
                </>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
