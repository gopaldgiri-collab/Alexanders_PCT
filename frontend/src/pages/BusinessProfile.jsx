import React, { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { Briefcase, Flag, MapPin, MessageSquare, Package, Users } from "lucide-react";
import { toast } from "sonner";
import { Panel, PanelHeading } from "@/components/alexander/Panel";
import { EmptyState, ErrorState, InlineLoader } from "@/components/alexander/States";
import { GoldButton, ProductCard, QuietButton, SectionHeading, StatTile, WorkCard } from "@/components/alexander/WorkCards";
import { BusinessLogoMark, BusinessTierBadge, ReputationMeter } from "@/components/alexander/BusinessCards";
import { ReportDialog } from "@/components/alexander/ReportDialog";
import { api, apiMessage } from "@/lib/api";
import { formatAlexCompact, formatDate } from "@/lib/format";

export default function BusinessProfile() {
  const { businessId } = useParams();
  const navigate = useNavigate();
  const [business, setBusiness] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const { data } = await api.get(`/businesses/${businessId}`);
      setBusiness(data);
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setLoading(false);
    }
  }, [businessId]);

  useEffect(() => { load(); }, [load]);

  const toggleFollow = async () => {
    setBusy(true);
    try {
      if (business.following) {
        await api.delete(`/businesses/${businessId}/follow`);
      } else {
        await api.post(`/businesses/${businessId}/follow`);
      }
      await load();
    } catch (err) {
      toast.error(apiMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const contact = async () => {
    setBusy(true);
    try {
      const { data } = await api.get(`/businesses/${businessId}/contact`);
      navigate(`/messages?citizen=${encodeURIComponent(data.alexander_id)}`);
    } catch (err) {
      toast.error(apiMessage(err));
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <InlineLoader label="Opening the business profile…" />;
  if (error) return <ErrorState message={error} onRetry={load} />;
  if (!business) return null;

  return (
    <div className="space-y-6" data-testid="business-profile">
      <Panel>
        <div className="flex flex-wrap items-start justify-between gap-5">
          <div className="flex min-w-0 items-start gap-4">
            <BusinessLogoMark business={business} size="lg" />
            <div className="min-w-0">
              <h1 className="display truncate text-2xl text-slate-100">{business.name}</h1>
              <p className="mono mt-1 text-[11px] uppercase tracking-[0.16em] text-slate-500">
                {business.category_label || business.category}
                {business.industry ? ` · ${business.industry.replaceAll("_", " ")}` : ""}
                {" · "}{business.business_code}
              </p>
              {business.tagline && <p className="mt-3 max-w-xl text-sm text-slate-300">{business.tagline}</p>}
              <div className="mt-4 flex flex-wrap items-center gap-3">
                <BusinessTierBadge level={business.level} label={business.level_label}
                  testId="business-tier" />
                <span className="mono inline-flex items-center gap-1 text-[10px] uppercase tracking-[0.14em] text-slate-500">
                  <MapPin className="h-3 w-3" />
                  {business.headquarters?.city || "Remote"}
                  {business.headquarters?.district ? ` · ${business.headquarters.district}` : ""}
                  {business.headquarters?.building ? ` · ${business.headquarters.building}` : ""}
                </span>
                <span className="mono text-[10px] uppercase tracking-[0.14em] text-slate-500">
                  Founded by {business.founder_alexander_id}
                </span>
                <span className="mono rounded-full border border-white/[0.10] px-2 py-0.5 text-[10px] uppercase tracking-[0.14em] text-slate-400">
                  {business.status}
                </span>
              </div>
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            {business.is_member && (
              <GoldButton onClick={() => navigate(`/business/${businessId}/manage`)}
                data-testid="manage-business">Manage</GoldButton>
            )}
            {!business.is_member && (
              <QuietButton disabled={busy} onClick={toggleFollow} data-testid="follow-business">
                {business.following ? "Following" : "Follow"}
              </QuietButton>
            )}
            {business.can_contact && (
              <QuietButton disabled={busy} onClick={contact} data-testid="contact-business">
                <MessageSquare className="h-3.5 w-3.5" /> Contact
              </QuietButton>
            )}
            {!business.is_member && (
              <ReportDialog
                targetType="BUSINESS"
                targetId={businessId}
                trigger={(
                  <button type="button"
                    className="mono inline-flex items-center gap-1.5 rounded-full border border-white/[0.10] px-4 py-2.5 text-[11px] uppercase tracking-[0.16em] text-slate-400 transition-colors hover:border-gold/30">
                    <Flag className="h-3.5 w-3.5" /> Report
                  </button>
                )}
              />
            )}
          </div>
        </div>

        <div className="mt-6 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <StatTile label="Team" value={business.team?.count ?? business.employees ?? 0} />
          <StatTile label="Products" value={business.products?.length ?? 0} />
          <StatTile label="Open opportunities" value={business.open_opportunities ?? 0} />
          <StatTile label={business.estimated_value_label || "Estimated value"}
            value={`${formatAlexCompact(business.estimated_value)} ALEX`} accent
            hint="Derived by Alexander — fictional" />
        </div>

        <div className="mt-6 grid gap-6 sm:grid-cols-2">
          <ReputationMeter score={business.reputation ?? 0} />
          <div className="space-y-1.5">
            <div className="flex items-baseline justify-between gap-3">
              <span className="eyebrow">Level progress</span>
              <span className="mono text-[11px] text-gold-deep">
                {business.level_progress?.label}
              </span>
            </div>
            <div className="progress-track h-1.5 w-full overflow-hidden rounded-full">
              <div className="progress-fill h-full rounded-full transition-all duration-500"
                style={{ width: `${business.level_progress?.percent ?? 0}%` }} />
            </div>
          </div>
        </div>
      </Panel>

      {(business.description || business.story) && (
        <Panel>
          <SectionHeading eyebrow="The business" title="Story" />
          {business.description && <p className="text-sm leading-relaxed text-slate-300">{business.description}</p>}
          {business.story && (
            <p className="mt-4 whitespace-pre-line text-sm leading-relaxed text-slate-400">{business.story}</p>
          )}
        </Panel>
      )}

      <Panel>
        <SectionHeading eyebrow="Opportunities" title="Work with this business"
          action={<Link to="/work" className="mono text-[10px] uppercase tracking-[0.16em] text-gold-light">Work Market</Link>} />
        {(business.opportunities || []).length === 0 ? (
          <EmptyState title="No open opportunities" icon={Briefcase}
            message="This business is not hiring right now." />
        ) : (
          <div className="grid gap-4 sm:grid-cols-2">
            {business.opportunities.map((listing) => (
              <WorkCard key={listing.listing_id} listing={listing}
                onOpen={() => navigate(`/work?listing=${listing.listing_id}`)} />
            ))}
          </div>
        )}
      </Panel>

      <Panel>
        <SectionHeading eyebrow="Creation" title="Products & services" />
        {(business.products || []).length === 0 ? (
          <EmptyState title="No published products" icon={Package}
            message="This business has not published a digital product yet." />
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {business.products.map((product) => (
              <ProductCard key={product.product_id} product={product}
                onOpen={() => navigate(`/products?product=${product.product_id}`)} />
            ))}
          </div>
        )}
      </Panel>

      <div className="grid gap-6 lg:grid-cols-2">
        <Panel>
          <SectionHeading eyebrow="People" title="Team" />
          {(business.team?.items || []).length === 0 ? (
            <EmptyState title="Team is private" icon={Users}
              message={`${business.team?.count ?? 0} citizen(s) work here.`} />
          ) : (
            <div className="space-y-1">
              {business.team.items.map((member) => (
                <div key={`${member.alexander_id}-${member.role}`}
                  className="flex items-center justify-between gap-3 border-b border-white/[0.06] py-3 last:border-0">
                  <Link to={`/citizen/${member.alexander_id}`}
                    className="mono truncate text-sm text-slate-200 hover:text-gold-light">
                    {member.alexander_id}
                  </Link>
                  <span className="mono shrink-0 text-[10px] uppercase tracking-[0.14em] text-slate-500">
                    {member.role_label}{member.title ? ` · ${member.title}` : ""}
                  </span>
                </div>
              ))}
              {business.team.hidden > 0 && (
                <p className="pt-3 text-[11px] text-slate-500">
                  {business.team.hidden} team member(s) keep their profile private.
                </p>
              )}
            </div>
          )}
        </Panel>

        <Panel>
          <SectionHeading eyebrow="Recognition" title="Achievements" />
          <div className="grid gap-2 sm:grid-cols-2">
            {(business.achievements || []).map((achievement) => (
              <div key={achievement.achievement_code}
                className={`rounded-xl border p-3 ${achievement.unlocked ? "border-gold/30 bg-gold/[0.06]" : "border-white/[0.08] bg-white/[0.02]"}`}>
                <p className={`text-sm ${achievement.unlocked ? "text-gold-deep" : "text-slate-400"}`}>
                  {achievement.label}
                </p>
                <p className="mt-1 text-[11px] text-slate-500">{achievement.description}</p>
              </div>
            ))}
          </div>
        </Panel>
      </div>

      {(business.activity || []).length > 0 && (
        <Panel>
          <SectionHeading eyebrow="Activity" title="Recent milestones" />
          <div className="space-y-1">
            {business.activity.map((event) => (
              <div key={event.event_id}
                className="flex items-center justify-between gap-3 border-b border-white/[0.06] py-2.5 last:border-0">
                <span className="truncate text-sm text-slate-300">{event.message}</span>
                <span className="mono shrink-0 text-[10px] uppercase tracking-[0.14em] text-slate-500">
                  {formatDate(event.created_at)}
                </span>
              </div>
            ))}
          </div>
        </Panel>
      )}

      <p className="px-2 text-[11px] text-slate-500">{business.disclaimer}</p>
    </div>
  );
}
