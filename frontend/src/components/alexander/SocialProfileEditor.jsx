import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ExternalLink, Star } from "lucide-react";
import { Panel, PanelHeading } from "@/components/alexander/Panel";
import { BadgeRow } from "@/components/alexander/BadgeChip";
import { EmptyState, InlineLoader } from "@/components/alexander/States";
import { FormError } from "@/components/alexander/FormError";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { api, apiMessage } from "@/lib/api";
import { formatAlexCompact } from "@/lib/format";
import { cn } from "@/lib/utils";
import { toast } from "sonner";

/**
 * Citizen-authored profile content only. Portfolio value, asset counts, visited
 * cities and badges are always derived server-side and can never be submitted.
 */
export const SocialProfileEditor = () => {
  const [profile, setProfile] = useState(null);
  const [title, setTitle] = useState("");
  const [bio, setBio] = useState("");
  const [featured, setFeatured] = useState([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const { data } = await api.get("/social/me/profile");
      setProfile(data);
      setTitle(data.digital_title || "");
      setBio(data.bio || "");
      setFeatured(data.featured_asset_ids || []);
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const limit = profile?.featured_limit ?? 6;

  const toggleFeatured = (assetId) => {
    setFeatured((current) => {
      if (current.includes(assetId)) return current.filter((id) => id !== assetId);
      if (current.length >= limit) {
        toast.error(`You can feature up to ${limit} holdings.`);
        return current;
      }
      return [...current, assetId];
    });
  };

  const save = async (event) => {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const { data } = await api.put("/social/me/profile", {
        digital_title: title,
        bio,
        featured_asset_ids: featured,
      });
      setProfile(data);
      toast.success("Public profile updated.");
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <InlineLoader label="Loading your public profile…" />;

  return (
    <div className="grid grid-cols-1 gap-8 lg:grid-cols-2" data-testid="social-profile-editor">
      <Panel testId="social-identity-card">
        <PanelHeading eyebrow="Digital society" title="Public citizen profile"
          description="This is how other citizens see you inside Alexander. Your real identity is never shown."
          action={profile?.alexander_id ? (
            <Link to={`/citizen/${profile.alexander_id}`} data-testid="social-view-public-profile"
              className="mono inline-flex items-center gap-1.5 text-[10px] uppercase tracking-[0.16em] text-slate-500 hover:text-gold-light">
              View public profile <ExternalLink className="h-3 w-3" aria-hidden="true" />
            </Link>
          ) : null} />

        <form onSubmit={save} className="space-y-5">
          <div className="space-y-2">
            <Label htmlFor="digital-title" className="text-xs uppercase tracking-[0.18em] text-slate-400">
              Digital title
            </Label>
            <Input id="digital-title" value={title} maxLength={profile?.title_max_length || 40}
              data-testid="social-title-input" onChange={(event) => setTitle(event.target.value)}
              className="h-11 border-white/10 bg-white/[0.03] text-slate-100" />
            <div className="flex flex-wrap gap-2 pt-1">
              {(profile?.suggested_titles || []).map((suggestion) => (
                <button key={suggestion} type="button" onClick={() => setTitle(suggestion)}
                  data-testid={`social-title-suggestion-${suggestion.replace(/\s+/g, "-")}`}
                  className="mono rounded-full border border-white/10 px-3 py-1 text-[10px] uppercase tracking-[0.16em] text-slate-500 hover:border-gold/30 hover:text-gold-light">
                  {suggestion}
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-2">
            <Label htmlFor="social-bio" className="text-xs uppercase tracking-[0.18em] text-slate-400">
              Public bio
            </Label>
            <Textarea id="social-bio" value={bio} maxLength={profile?.bio_max_length || 280}
              data-testid="social-bio-input" onChange={(event) => setBio(event.target.value)}
              className="min-h-[110px] border-white/10 bg-white/[0.03] text-slate-100" />
            <p className="mono text-[10px] uppercase tracking-[0.16em] text-slate-600">
              {bio.length}/{profile?.bio_max_length || 280}
            </p>
          </div>

          <FormError message={error} testId="social-profile-error" />
          <Button type="submit" disabled={busy} data-testid="social-profile-save"
            className="h-11 rounded-full bg-gold px-7 text-obsidian hover:bg-gold-light active:scale-95">
            {busy ? "Saving…" : "Save public profile"}
          </Button>
        </form>

        {profile?.badges?.length > 0 && (
          <div className="mt-8">
            <p className="eyebrow mb-3">Badges</p>
            <BadgeRow badges={profile.badges} max={6} />
          </div>
        )}
      </Panel>

      <Panel testId="social-featured-card">
        <PanelHeading eyebrow="Showcase" title="Featured holdings"
          description={`Choose up to ${limit} holdings to display publicly. Everything else stays private.`} />
        {profile?.ownable_assets?.length ? (
          <ul className="max-h-[26rem] space-y-2 overflow-y-auto pr-1" data-testid="social-featured-list">
            {profile.ownable_assets.map((asset) => {
              const selected = featured.includes(asset.asset_id);
              return (
                <li key={asset.asset_id}>
                  <button type="button" onClick={() => toggleFeatured(asset.asset_id)}
                    data-testid={`social-featured-toggle-${asset.asset_code}`}
                    aria-pressed={selected}
                    className={cn(
                      "flex w-full items-center gap-4 rounded-lg border px-4 py-3 text-left transition-colors",
                      selected ? "border-gold/40 bg-gold/[0.06]"
                        : "border-white/[0.07] hover:border-gold/25"
                    )}>
                    <Star className={cn("h-4 w-4", selected ? "text-gold" : "text-slate-600")}
                      aria-hidden="true" />
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-sm text-slate-200">{asset.name}</span>
                      <span className="mono block text-[10px] uppercase tracking-[0.16em] text-slate-600">
                        {String(asset.asset_type || "").replace(/_/g, " ")}
                        {asset.city ? ` · ${asset.city}` : ""}
                      </span>
                    </span>
                    <span className="mono text-xs text-gold-light">
                      {formatAlexCompact(asset.current_value)}
                    </span>
                  </button>
                </li>
              );
            })}
          </ul>
        ) : (
          <EmptyState title="You do not own any assets yet."
            message="Acquire property, land or vehicles in the marketplace to showcase them."
            testId="social-featured-empty" />
        )}
        <p className="mono mt-5 text-[10px] uppercase tracking-[0.16em] text-slate-600">
          {featured.length}/{limit} featured · Save to publish
        </p>
      </Panel>
    </div>
  );
};
