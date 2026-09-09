import { useState } from "react";
import { Upload } from "lucide-react";
import { Panel, PanelHeading, FieldRow } from "@/components/alexander/Panel";
import { AvatarOrb } from "@/components/alexander/AvatarOrb";
import { AlexBalance } from "@/components/alexander/AlexBalance";
import { StatusBadge } from "@/components/alexander/StatusBadge";
import { SocialProfileEditor } from "@/components/alexander/SocialProfileEditor";
import { EmptyState } from "@/components/alexander/States";
import { FormError } from "@/components/alexander/FormError";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { api, apiMessage } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { formatDate } from "@/lib/format";
import { toast } from "sonner";

export default function Profile() {
  const { session, refresh } = useAuth();
  const identity = session?.identity;
  const [tagline, setTagline] = useState(identity?.tagline || "");
  const [country, setCountry] = useState(identity?.country || "");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const save = async (event) => {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api.patch("/profile/me", { tagline, country });
      await refresh();
      toast.success("Profile updated.");
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const upload = async (file) => {
    if (!file) return;
    setBusy(true);
    setError("");
    try {
      const form = new FormData();
      form.append("file", file);
      const { data } = await api.post("/avatar/upload", form);
      await api.put("/avatar", { media_path: data.media_path });
      await refresh();
      toast.success("Avatar updated.");
    } catch (err) {
      setError(apiMessage(err, "That image could not be uploaded."));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div data-testid="profile-page" className="space-y-8">
      <Panel testId="profile-public-card">
        <div className="flex flex-col gap-6 sm:flex-row sm:items-center">
          <AvatarOrb src={session?.avatar?.image_url} size="xl" testId="profile-avatar" />
          <div className="flex-1">
            <p className="eyebrow mb-2">Public identity</p>
            <h1 data-testid="profile-alexander-id" className="mono text-2xl text-gold-light sm:text-3xl">
              {identity?.alexander_id || "—"}
            </h1>
            <p className="mt-3 text-sm text-slate-300">{identity?.tagline || "No tagline yet."}</p>
            <div className="mt-4 flex flex-wrap items-center gap-3">
              <StatusBadge status={session?.account?.status} testId="profile-status-badge" />
              <span className="text-xs text-slate-500">Citizen since {formatDate(identity?.created_at)}</span>
            </div>
          </div>
          <div className="sm:text-right">
            <p className="eyebrow mb-2">Balance</p>
            <AlexBalance balance={session?.wallet?.total ?? session?.wallet?.balance} currency={session?.wallet?.currency} testId="profile-alex-balance" />
          </div>
        </div>
      </Panel>

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-2">
        <Panel testId="profile-edit-card">
          <PanelHeading eyebrow="Editable" title="Profile details"
            description="Only what you choose appears in the world. Your Alexander ID is permanent." />
          <form onSubmit={save} className="space-y-5">
            <div className="space-y-2">
              <Label htmlFor="tagline" className="text-xs uppercase tracking-[0.18em] text-slate-400">Tagline</Label>
              <Textarea id="tagline" maxLength={140} data-testid="profile-tagline-input" value={tagline}
                onChange={(e) => setTagline(e.target.value)}
                className="min-h-[90px] border-white/10 bg-white/[0.03] text-slate-100" />
            </div>
            <div className="space-y-2">
              <Label htmlFor="country" className="text-xs uppercase tracking-[0.18em] text-slate-400">Region</Label>
              <Input id="country" maxLength={56} data-testid="profile-country-input" value={country}
                onChange={(e) => setCountry(e.target.value)}
                className="h-11 border-white/10 bg-white/[0.03] text-slate-100" />
            </div>
            <FormError message={error} testId="profile-error" />
            <div className="flex flex-wrap items-center gap-4">
              <Button type="submit" disabled={busy} data-testid="profile-save-button"
                className="h-11 rounded-full bg-gold px-7 text-obsidian hover:bg-gold-light active:scale-95">
                {busy ? "Saving…" : "Save profile"}
              </Button>
              <label data-testid="profile-upload-label"
                className="flex cursor-pointer items-center gap-2 rounded-full border border-white/15 px-5 py-2.5 text-sm text-slate-300 transition-colors hover:border-gold/40 hover:text-gold-light">
                <Upload className="h-4 w-4" /> Change avatar
                <input type="file" accept="image/png,image/jpeg,image/webp" className="hidden"
                  data-testid="profile-upload-input" onChange={(e) => upload(e.target.files?.[0])} />
              </label>
            </div>
          </form>
        </Panel>

        <div className="space-y-8">
          <Panel testId="profile-meta-card">
            <PanelHeading eyebrow="Record" title="Identity record" />
            <dl>
              <FieldRow label="Alexander ID" value={identity?.alexander_id || "—"} mono testId="profile-meta-id" />
              <FieldRow label="Reputation" value={`${identity?.reputation ?? 0} · foundation`} testId="profile-meta-reputation" />
              <FieldRow label="Region" value={identity?.country || "Unstated"} testId="profile-meta-region" />
              <FieldRow label="Profile created" value={formatDate(identity?.created_at)} testId="profile-meta-created" />
            </dl>
          </Panel>

          <Panel testId="profile-achievements-card">
            <PanelHeading eyebrow="Awarded by Alexander" title="Badges" />
            <EmptyState title="Badges appear on your public profile."
              message="Alexander awards badges automatically from your digital life — see the Public citizen profile section below."
              testId="profile-achievements-empty" />
          </Panel>
        </div>
      </div>

      <SocialProfileEditor />
    </div>
  );
}
