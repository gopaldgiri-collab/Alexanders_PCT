import React, { useCallback, useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { Home, Lock, MapPin, Plane, Wallet2 } from "lucide-react";
import { Panel, PanelHeading } from "@/components/alexander/Panel";
import { AvatarOrb } from "@/components/alexander/AvatarOrb";
import { AssetCard } from "@/components/alexander/AssetCard";
import { BadgeRow } from "@/components/alexander/BadgeChip";
import { PresenceDot } from "@/components/alexander/PresenceDot";
import { RelationshipActions } from "@/components/alexander/RelationshipActions";
import { ReportDialog } from "@/components/alexander/ReportDialog";
import { EmptyState, ErrorState, InlineLoader } from "@/components/alexander/States";
import { api, apiCode, apiMessage } from "@/lib/api";
import { useSocial } from "@/context/SocialContext";
import { formatAlex, formatAlexCompact, formatRelative, formatYear } from "@/lib/format";

const VISIBILITY_LABEL = { PUBLIC: "Public", LIMITED: "Limited", PRIVATE: "Private" };

function Stat({ label, value, hint, icon: Icon, testId }) {
  return (
    <div className="rounded-lg border border-white/[0.07] bg-[rgba(18,18,26,0.5)] p-5" data-testid={testId}>
      <p className="mono flex items-center gap-2 text-[10px] uppercase tracking-[0.16em] text-slate-600">
        {Icon && <Icon className="h-3 w-3" aria-hidden="true" />} {label}
      </p>
      <p className="mono mt-3 text-lg text-gold-light">{value}</p>
      {hint && <p className="mt-1 text-[11px] text-slate-500">{hint}</p>}
    </div>
  );
}

export default function CitizenProfilePage() {
  const { alexanderId } = useParams();
  const { refreshOverview } = useSocial();
  const [profile, setProfile] = useState(null);
  const [activity, setActivity] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notFound, setNotFound] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    setNotFound(false);
    try {
      const { data } = await api.get(`/citizens/${alexanderId}`);
      setProfile(data);
      if (data?.show_activity && !data?.private && !data?.limited) {
        try {
          const { data: feed } = await api.get(`/citizens/${alexanderId}/activity`);
          setActivity(feed.items || []);
        } catch {
          setActivity([]);
        }
      } else {
        setActivity([]);
      }
    } catch (err) {
      if (apiCode(err) === "CITIZEN_NOT_FOUND") setNotFound(true);
      else setError(apiMessage(err));
    } finally {
      setLoading(false);
    }
  }, [alexanderId]);

  useEffect(() => { load(); }, [load]);

  const onRelationshipChanged = async () => {
    await Promise.all([load(), refreshOverview()]);
  };

  if (loading) return <InlineLoader label="Opening the citizen record…" />;
  if (notFound) {
    return (
      <EmptyState title="This citizen is not available."
        message="The Alexander ID may not exist, or this citizen is not open to interaction."
        icon={Lock} testId="citizen-not-found" />
    );
  }
  if (error || !profile) return <ErrorState message={error} onRetry={load} testId="citizen-error" />;

  const lifestyle = profile.lifestyle || {};
  const isRestricted = profile.private || profile.limited;

  return (
    <div data-testid="citizen-profile-page" className="space-y-10">
      <Panel testId="citizen-hero-card">
        <div className="flex flex-col gap-6 sm:flex-row sm:items-start">
          <AvatarOrb src={profile.avatar_url} size="xl" testId="citizen-avatar" />
          <div className="flex-1">
            <p className="eyebrow mb-2">Alexander citizen</p>
            <h1 className="mono text-2xl text-gold-light sm:text-3xl" data-testid="citizen-alexander-id">
              {profile.alexander_id}
            </h1>
            <p className="mt-2 text-sm text-slate-300" data-testid="citizen-title">
              {profile.digital_title || (profile.private ? "Private Citizen" : "Citizen of Alexander")}
            </p>
            {profile.bio && (
              <p className="mt-3 max-w-2xl text-sm text-slate-400" data-testid="citizen-bio">{profile.bio}</p>
            )}

            <div className="mt-4 flex flex-wrap items-center gap-4">
              {profile.presence && (
                <PresenceDot status={profile.presence} label={profile.presence_label}
                  testId="citizen-presence" />
              )}
              {profile.location?.city && (
                <span className="mono inline-flex items-center gap-1.5 text-[10px] uppercase tracking-[0.16em] text-slate-500"
                  data-testid="citizen-location">
                  <MapPin className="h-3 w-3" aria-hidden="true" /> {profile.location.city}
                  {profile.location.country ? `, ${profile.location.country}` : ""}
                </span>
              )}
              {profile.member_since && (
                <span className="mono text-[10px] uppercase tracking-[0.16em] text-slate-600"
                  data-testid="citizen-member-since">
                  Member since {formatYear(profile.member_since)}
                </span>
              )}
              <span className="mono inline-flex items-center gap-1.5 text-[10px] uppercase tracking-[0.16em] text-slate-600"
                data-testid="citizen-visibility">
                <Lock className="h-3 w-3" aria-hidden="true" />
                {VISIBILITY_LABEL[profile.visibility] || "Public"}
              </span>
            </div>

            {profile.counts && (
              <div className="mt-5 flex flex-wrap gap-6" data-testid="citizen-counts">
                <span className="mono text-[11px] uppercase tracking-[0.16em] text-slate-500">
                  {profile.counts.connections} connections
                </span>
                <span className="mono text-[11px] uppercase tracking-[0.16em] text-slate-500">
                  {profile.counts.followers} followers
                </span>
                <span className="mono text-[11px] uppercase tracking-[0.16em] text-slate-500">
                  {profile.counts.following} following
                </span>
              </div>
            )}

            {!profile.is_self && (
              <div className="mt-6 flex flex-wrap items-center gap-4">
                <RelationshipActions alexanderId={profile.alexander_id}
                  relationship={profile.relationship} onChanged={onRelationshipChanged} />
              </div>
            )}
          </div>
        </div>

        {profile.badges?.length > 0 && (
          <BadgeRow badges={profile.badges} max={6} className="mt-8" />
        )}
      </Panel>

      {profile.private && (
        <EmptyState title="This citizen keeps their digital life private."
          message="You can still follow or request a connection if they allow it."
          icon={Lock} testId="citizen-private-state" />
      )}

      {profile.limited && !profile.private && (
        <EmptyState title="This citizen shares their digital life with connections only."
          message="Connect with them to see their holdings, location and journey."
          icon={Lock} testId="citizen-limited-state" />
      )}

      {!isRestricted && (
        <>
          <section className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
            <Stat label="Digital portfolio" icon={Wallet2}
              value={`${formatAlexCompact(lifestyle.digital_portfolio)} ALEX`}
              hint={`${formatAlex(lifestyle.digital_portfolio)} ALEX`}
              testId="citizen-stat-portfolio" />
            <Stat label="Digital assets" value={lifestyle.assets ?? 0}
              hint="Holdings inside the Alexander world" testId="citizen-stat-assets" />
            <Stat label="Cities visited" icon={Plane} value={lifestyle.cities_visited ?? 0}
              hint={`${lifestyle.countries_visited ?? 0} countries`} testId="citizen-stat-cities" />
            <Stat label="Digital home" icon={Home}
              value={profile.home?.private ? "Private" : (profile.home?.name || "None")}
              hint={profile.home?.city || "No home established"} testId="citizen-stat-home" />
          </section>

          <section>
            <p className="eyebrow mb-5">Featured holdings</p>
            {profile.featured_assets?.length ? (
              <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3"
                data-testid="citizen-featured-assets">
                {profile.featured_assets.map((asset) => (
                  <AssetCard key={asset.asset_id} asset={asset} />
                ))}
              </div>
            ) : (
              <EmptyState title="No holdings are showcased publicly."
                message="Citizens choose exactly which assets appear on their profile."
                testId="citizen-featured-empty" />
            )}
          </section>

          <div className="grid grid-cols-1 gap-8 lg:grid-cols-2">
            <Panel testId="citizen-activity-card">
              <PanelHeading eyebrow="Journey" title="Recent activity" />
              {activity.length ? (
                <ul className="space-y-4" data-testid="citizen-activity-list">
                  {activity.map((item) => (
                    <li key={item.activity_id} className="border-b border-white/5 pb-3">
                      <p className="text-sm text-slate-300">{item.message}</p>
                      <p className="mono mt-1 text-[10px] uppercase tracking-[0.16em] text-slate-600">
                        {formatRelative(item.created_at)}
                      </p>
                    </li>
                  ))}
                </ul>
              ) : (
                <EmptyState title="No public activity yet." testId="citizen-activity-empty" />
              )}
            </Panel>

            <Panel testId="citizen-travel-card">
              <PanelHeading eyebrow="World" title="Places visited"
                description="Visited locations are private unless a citizen chooses to share them." />
              {profile.visited_locations?.length ? (
                <ul className="space-y-3" data-testid="citizen-visited-list">
                  {profile.visited_locations.map((visit) => (
                    <li key={`${visit.city}-${visit.last_visited_at}`}
                      className="flex items-center justify-between gap-3 border-b border-white/5 pb-2">
                      <span className="text-sm text-slate-300">
                        {visit.city}{visit.country ? `, ${visit.country}` : ""}
                      </span>
                      <span className="mono text-[10px] uppercase tracking-[0.16em] text-slate-600">
                        {visit.visit_count} visit{visit.visit_count === 1 ? "" : "s"}
                      </span>
                    </li>
                  ))}
                </ul>
              ) : (
                <EmptyState title="Visited locations are private." icon={Lock}
                  testId="citizen-visited-empty" />
              )}
            </Panel>
          </div>
        </>
      )}

      <div className="flex flex-wrap items-center justify-between gap-4">
        <p className="text-xs text-slate-600" data-testid="citizen-disclaimer">{profile.disclaimer}</p>
        {!profile.is_self && <ReportDialog alexanderId={profile.alexander_id} targetType="PROFILE" />}
      </div>
    </div>
  );
}
