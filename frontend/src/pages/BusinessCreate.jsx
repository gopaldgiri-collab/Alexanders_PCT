import React, { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowLeft, ArrowRight, Check, Sparkles } from "lucide-react";
import { toast } from "sonner";
import { Panel, PanelHeading } from "@/components/alexander/Panel";
import { ErrorState, InlineLoader } from "@/components/alexander/States";
import { GoldButton, QuietButton } from "@/components/alexander/WorkCards";
import { BusinessLogoMark, BusinessTierBadge } from "@/components/alexander/BusinessCards";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { api, apiMessage } from "@/lib/api";
import { formatAlex, formatAlexCompact } from "@/lib/format";
import { cn } from "@/lib/utils";

const STEPS = [
  { id: 1, title: "Name Your Empire", eyebrow: "Step one" },
  { id: 2, title: "Choose Your Industry", eyebrow: "Step two" },
  { id: 3, title: "Choose Your Headquarters", eyebrow: "Step three" },
  { id: 4, title: "Define Your Vision", eyebrow: "Step four" },
  { id: 5, title: "Launch", eyebrow: "Step five" },
];

export default function BusinessCreate() {
  const navigate = useNavigate();
  const [config, setConfig] = useState(null);
  const [cities, setCities] = useState([]);
  const [wallet, setWallet] = useState(null);
  const [step, setStep] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [created, setCreated] = useState(null);
  const [form, setForm] = useState({
    name: "", short_name: "", category: "", industry: "", city_id: "",
    tagline: "", description: "", story: "", initial_capital: "",
  });

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [cfg, world, walletData] = await Promise.all([
        api.get("/businesses/config"),
        api.get("/world/cities", { params: { limit: 60 } }),
        api.get("/wallet"),
      ]);
      setConfig(cfg.data);
      setCities(world.data?.cities || []);
      setWallet(walletData.data);
      setForm((prev) => ({
        ...prev,
        initial_capital: prev.initial_capital || cfg.data?.limits?.min_capital || "",
      }));
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const industries = useMemo(() => {
    const found = (config?.categories || []).find((c) => c.category === form.category);
    return found?.industries || [];
  }, [config, form.category]);

  const update = (field) => (event) =>
    setForm((prev) => ({ ...prev, [field]: event.target.value }));

  const canAdvance = () => {
    if (step === 1) return form.name.trim().length >= 3;
    if (step === 2) return Boolean(form.category);
    if (step === 3) return true;
    if (step === 4) return true;
    return true;
  };

  const launch = async () => {
    setBusy(true);
    try {
      const { data } = await api.post("/businesses", {
        name: form.name.trim(),
        short_name: form.short_name.trim() || undefined,
        category: form.category,
        industry: form.industry || undefined,
        city_id: form.city_id || undefined,
        tagline: form.tagline.trim() || undefined,
        description: form.description.trim() || undefined,
        story: form.story.trim() || undefined,
        initial_capital: form.initial_capital || undefined,
      });
      setCreated(data);
      toast.success("Your company now exists in Alexander.");
    } catch (err) {
      toast.error(apiMessage(err));
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <InlineLoader label="Preparing your founding documents…" />;
  if (error) return <ErrorState message={error} onRetry={load} />;

  if (created) {
    return (
      <div className="space-y-6" data-testid="business-created">
        <Panel className="text-center">
          <Sparkles className="mx-auto h-8 w-8 text-gold-deep" />
          <h1 className="display mt-4 text-2xl text-slate-100 sm:text-3xl">
            Your company now exists in Alexander.
          </h1>
          <div className="mt-8 flex flex-col items-center gap-3">
            <BusinessLogoMark business={created} size="lg" />
            <p className="display text-xl text-slate-100">{created.name}</p>
            <p className="mono text-[11px] uppercase tracking-[0.18em] text-gold-deep">
              {created.business_code}
            </p>
            <BusinessTierBadge level={created.level} label={created.level_label} />
          </div>
          <div className="mx-auto mt-8 grid max-w-lg gap-3 text-left sm:grid-cols-2">
            <div className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-4">
              <p className="eyebrow">Founder</p>
              <p className="mono mt-1 text-sm text-slate-200">{created.founder_alexander_id}</p>
            </div>
            <div className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-4">
              <p className="eyebrow">Headquarters</p>
              <p className="mt-1 text-sm text-slate-200">
                {created.headquarters?.city || "Remote"}
                {created.headquarters?.country ? ` · ${created.headquarters.country}` : ""}
              </p>
            </div>
            <div className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-4">
              <p className="eyebrow">Status</p>
              <p className="mono mt-1 text-sm text-slate-200">{created.status}</p>
            </div>
            <div className="rounded-xl border border-gold/25 bg-gold/[0.07] p-4">
              <p className="eyebrow">Estimated value</p>
              <p className="mono mt-1 text-sm text-gold-deep">
                {formatAlexCompact(created.estimated_value)} ALEX
              </p>
            </div>
          </div>
          <div className="mt-8 flex flex-wrap justify-center gap-3">
            <GoldButton onClick={() => navigate(`/business/${created.business_id}/manage`)}
              data-testid="open-business-dashboard">
              Open the command console
            </GoldButton>
            <QuietButton onClick={() => navigate(`/business/${created.business_id}`)}>
              View public profile
            </QuietButton>
          </div>
          <p className="mt-6 text-[11px] text-slate-500">{config?.disclaimer}</p>
        </Panel>
      </div>
    );
  }

  const current = STEPS[step - 1];

  return (
    <div className="space-y-6" data-testid="business-create">
      <Panel>
        <PanelHeading eyebrow="Found a business" title="Build something that outlives the day"
          description="You have ALEX, skills and a world. Turn them into an organization." />
        <div className="flex flex-wrap items-center gap-2">
          {STEPS.map((item) => (
            <div key={item.id}
              className={cn("mono flex items-center gap-2 rounded-full border px-3 py-1.5 text-[10px] uppercase tracking-[0.14em]",
                item.id === step ? "border-gold/50 text-gold-deep"
                  : item.id < step ? "border-gold/25 text-gold-light" : "border-white/[0.10] text-slate-500")}>
              {item.id < step ? <Check className="h-3 w-3" /> : <span>{item.id}</span>}
              {item.title}
            </div>
          ))}
        </div>
      </Panel>

      <Panel>
        <PanelHeading eyebrow={current.eyebrow} title={current.title} />

        {step === 1 && (
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <Label htmlFor="biz-name">Business name</Label>
              <Input id="biz-name" value={form.name} onChange={update("name")}
                placeholder="Alexander Global Technologies" maxLength={80}
                data-testid="business-name-input" />
              <p className="mt-2 text-[11px] text-slate-500">
                Real-world brand names cannot be claimed. This is your own digital identity.
              </p>
            </div>
            <div>
              <Label htmlFor="biz-short">Short name</Label>
              <Input id="biz-short" value={form.short_name} onChange={update("short_name")}
                placeholder="AGT" maxLength={24} />
            </div>
          </div>
        )}

        {step === 2 && (
          <div className="space-y-5">
            <div className="grid gap-2 sm:grid-cols-3">
              {(config?.categories || []).map((item) => (
                <button key={item.category} type="button"
                  onClick={() => setForm((prev) => ({ ...prev, category: item.category, industry: "" }))}
                  data-testid={`category-${item.category}`}
                  className={cn("rounded-xl border p-4 text-left transition-colors",
                    form.category === item.category
                      ? "border-gold/45 bg-gold/[0.07]" : "border-white/[0.08] bg-white/[0.02] hover:border-gold/30")}>
                  <p className="text-sm text-slate-100">{item.label}</p>
                  <p className="mono mt-1 text-[10px] uppercase tracking-[0.14em] text-slate-500">
                    {item.industries.length} industries
                  </p>
                </button>
              ))}
            </div>
            {industries.length > 0 && (
              <div>
                <p className="eyebrow mb-2">Industry</p>
                <div className="flex flex-wrap gap-2">
                  {industries.map((industry) => (
                    <button key={industry} type="button"
                      onClick={() => setForm((prev) => ({ ...prev, industry }))}
                      className={cn("mono rounded-full border px-3 py-1.5 text-[10px] uppercase tracking-[0.14em] transition-colors",
                        form.industry === industry ? "border-gold/50 text-gold-deep"
                          : "border-white/[0.10] text-slate-400 hover:border-gold/30")}>
                      {industry.replaceAll("_", " ")}
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {step === 3 && (
          <div className="space-y-4">
            <p className="text-sm text-slate-400">
              Choose a city that already exists in the Alexander world. You can move later.
            </p>
            <div className="grid max-h-80 gap-2 overflow-y-auto pr-1 sm:grid-cols-3">
              {cities.map((city) => (
                <button key={city.city_id || city.id} type="button"
                  onClick={() => setForm((prev) => ({ ...prev, city_id: city.city_id || city.id }))}
                  data-testid={`city-${city.code || city.city_id}`}
                  className={cn("rounded-xl border p-3 text-left transition-colors",
                    form.city_id === (city.city_id || city.id)
                      ? "border-gold/45 bg-gold/[0.07]" : "border-white/[0.08] bg-white/[0.02] hover:border-gold/30")}>
                  <p className="truncate text-sm text-slate-100">{city.name}</p>
                  <p className="mono mt-0.5 truncate text-[10px] uppercase tracking-[0.14em] text-slate-500">
                    {city.country || city.country_name || "—"}
                  </p>
                </button>
              ))}
            </div>
          </div>
        )}

        {step === 4 && (
          <div className="space-y-4">
            <div>
              <Label htmlFor="biz-tagline">Tagline</Label>
              <Input id="biz-tagline" value={form.tagline} onChange={update("tagline")}
                placeholder="Engineering the Alexander future" maxLength={140} />
            </div>
            <div>
              <Label htmlFor="biz-description">What does your business do?</Label>
              <Textarea id="biz-description" value={form.description} onChange={update("description")}
                rows={4} maxLength={2000} data-testid="business-description-input" />
            </div>
            <div>
              <Label htmlFor="biz-story">Your story</Label>
              <Textarea id="biz-story" value={form.story} onChange={update("story")}
                rows={4} maxLength={4000} />
            </div>
          </div>
        )}

        {step === 5 && (
          <div className="space-y-5">
            <div className="rounded-xl border border-gold/25 bg-gold/[0.06] p-5">
              <p className="eyebrow">Founding capital</p>
              <div className="mt-3 max-w-xs">
                <Input value={form.initial_capital} onChange={update("initial_capital")}
                  inputMode="numeric" placeholder="1000000" data-testid="business-capital-input" />
              </div>
              <p className="mono mt-3 text-[11px] uppercase tracking-[0.14em] text-slate-500">
                Wallet available: {formatAlex(wallet?.available)} ALEX
              </p>
              <p className="mt-2 text-[11px] text-slate-500">
                Minimum {formatAlex(config?.limits?.min_capital)} ALEX. Capital moves from your
                personal wallet into the business treasury through the Alexander economy and is
                recorded in the ledger.
              </p>
            </div>
            <dl className="grid gap-3 sm:grid-cols-2">
              {[
                ["Name", form.name || "—"],
                ["Industry", form.industry ? form.industry.replaceAll("_", " ") : form.category || "—"],
                ["Headquarters", cities.find((c) => (c.city_id || c.id) === form.city_id)?.name || "Remote"],
                ["Tagline", form.tagline || "—"],
              ].map(([label, value]) => (
                <div key={label} className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-4">
                  <p className="eyebrow">{label}</p>
                  <p className="mt-1 truncate text-sm text-slate-200">{value}</p>
                </div>
              ))}
            </dl>
          </div>
        )}

        <div className="mt-8 flex items-center justify-between gap-3">
          <QuietButton onClick={() => (step === 1 ? navigate("/business") : setStep(step - 1))}>
            <ArrowLeft className="h-3.5 w-3.5" /> {step === 1 ? "Cancel" : "Back"}
          </QuietButton>
          {step < 5 ? (
            <GoldButton disabled={!canAdvance()} onClick={() => setStep(step + 1)}
              data-testid="wizard-next">
              Continue <ArrowRight className="h-3.5 w-3.5" />
            </GoldButton>
          ) : (
            <GoldButton disabled={busy} onClick={launch} data-testid="wizard-launch">
              {busy ? "Founding…" : "Launch business"}
            </GoldButton>
          )}
        </div>
      </Panel>
    </div>
  );
}
