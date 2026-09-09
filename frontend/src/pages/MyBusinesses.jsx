import React, { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Briefcase, Building2 } from "lucide-react";
import { toast } from "sonner";
import { Panel, PanelHeading } from "@/components/alexander/Panel";
import { EmptyState, ErrorState, InlineLoader } from "@/components/alexander/States";
import { GoldButton, QuietButton, SectionHeading, StatTile } from "@/components/alexander/WorkCards";
import { BusinessCard, BusinessEmptyState } from "@/components/alexander/BusinessCards";
import { api, apiMessage } from "@/lib/api";
import { formatAlexCompact } from "@/lib/format";

export default function MyBusinesses() {
  const navigate = useNavigate();
  const [mine, setMine] = useState(null);
  const [employment, setEmployment] = useState(null);
  const [transfers, setTransfers] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [own, work, offers] = await Promise.all([
        api.get("/businesses/mine"),
        api.get("/businesses/employment"),
        api.get("/businesses/transfers"),
      ]);
      setMine(own.data);
      setEmployment(work.data);
      setTransfers(offers.data);
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const respondInvite = async (memberId, accept) => {
    setBusy(true);
    try {
      await api.post(`/businesses/members/${memberId}/respond`, { accept });
      toast.success(accept ? "You joined the business." : "Invitation declined.");
      await load();
    } catch (err) {
      toast.error(apiMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const respondTransfer = async (transferId, accept) => {
    setBusy(true);
    try {
      await api.post(`/businesses/transfers/${transferId}/respond`, { accept });
      toast.success(accept ? "Ownership accepted." : "Offer declined.");
      await load();
    } catch (err) {
      toast.error(apiMessage(err));
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <InlineLoader label="Loading your businesses…" />;
  if (error) return <ErrorState message={error} onRetry={load} />;

  const summary = mine?.summary || {};

  return (
    <div className="space-y-6" data-testid="my-businesses">
      <Panel>
        <PanelHeading
          eyebrow="Entrepreneurship"
          title="My Companies"
          description="Everything you own and everywhere you work inside Alexander."
          action={(
            <div className="flex flex-wrap gap-2">
              <QuietButton onClick={() => navigate("/business")}>Discover</QuietButton>
              <GoldButton onClick={() => navigate("/business/new")}
                disabled={!summary.can_create} data-testid="create-business-button">
                Found a business
              </GoldButton>
            </div>
          )}
        />
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <StatTile label="Businesses owned" value={summary.owned_count ?? 0} accent />
          <StatTile label="Employed at" value={summary.employed_count ?? 0} />
          <StatTile label="Business revenue" value={`${formatAlexCompact(summary.total_revenue)} ALEX`} />
          <StatTile label="Earned from businesses"
            value={`${formatAlexCompact(employment?.summary?.total_earned_from_businesses)} ALEX`} />
        </div>
      </Panel>

      {(mine?.invites || []).length > 0 && (
        <Panel>
          <SectionHeading eyebrow="Invitations" title="You have been invited" />
          <div className="space-y-3">
            {mine.invites.map((invite) => (
              <div key={invite.member_id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-gold/20 bg-gold/[0.05] p-4">
                <div>
                  <p className="display text-base text-slate-100">{invite.name}</p>
                  <p className="mono mt-1 text-[10px] uppercase tracking-[0.16em] text-slate-500">
                    {invite.my_role_label}{invite.my_title ? ` · ${invite.my_title}` : ""}
                    {invite.my_salary && invite.my_salary !== "0"
                      ? ` · ${formatAlexCompact(invite.my_salary)} ALEX per run` : ""}
                  </p>
                </div>
                <div className="flex gap-2">
                  <GoldButton disabled={busy} onClick={() => respondInvite(invite.member_id, true)}
                    data-testid={`accept-invite-${invite.member_id}`}>Accept</GoldButton>
                  <QuietButton disabled={busy} onClick={() => respondInvite(invite.member_id, false)}>
                    Decline
                  </QuietButton>
                </div>
              </div>
            ))}
          </div>
        </Panel>
      )}

      {(transfers?.items || []).length > 0 && (
        <Panel>
          <SectionHeading eyebrow="Ownership" title="Ownership offered to you" />
          <div className="space-y-3">
            {transfers.items.map((offer) => (
              <div key={offer.transfer_id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-gold/25 bg-gold/[0.06] p-4">
                <div>
                  <p className="display text-base text-slate-100">{offer.business_name}</p>
                  <p className="mono mt-1 text-[10px] uppercase tracking-[0.16em] text-slate-500">
                    {offer.percent}% {offer.include_control ? "· includes control" : ""}
                  </p>
                  {offer.message && <p className="mt-2 text-xs text-slate-400">{offer.message}</p>}
                </div>
                <div className="flex gap-2">
                  <GoldButton disabled={busy} onClick={() => respondTransfer(offer.transfer_id, true)}>
                    Accept
                  </GoldButton>
                  <QuietButton disabled={busy} onClick={() => respondTransfer(offer.transfer_id, false)}>
                    Decline
                  </QuietButton>
                </div>
              </div>
            ))}
          </div>
        </Panel>
      )}

      <Panel>
        <SectionHeading eyebrow="Owned" title="Businesses you own" />
        {(mine?.owned || []).length === 0 ? (
          <BusinessEmptyState onCreate={() => navigate("/business/new")} />
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {mine.owned.map((business) => (
              <BusinessCard key={business.business_id} business={business}
                to={`/business/${business.business_id}/manage`}
                testId={`owned-business-${business.business_code}`} />
            ))}
          </div>
        )}
      </Panel>

      <Panel>
        <SectionHeading eyebrow="Career" title="Where you work" />
        {(employment?.current || []).length === 0 ? (
          <EmptyState title="You are not employed by a business yet" icon={Briefcase}
            message="Apply for a business opportunity in the Work Market to join a team." />
        ) : (
          <div className="space-y-2">
            {employment.current.map((job) => (
              <div key={job.member_id}
                className="flex flex-wrap items-center justify-between gap-3 border-b border-white/[0.06] py-3 last:border-0">
                <div className="min-w-0">
                  <p className="truncate text-sm text-slate-200">{job.business_name}</p>
                  <p className="mono mt-0.5 text-[10px] uppercase tracking-[0.16em] text-slate-500">
                    {job.role_label}{job.title ? ` · ${job.title}` : ""}{job.city ? ` · ${job.city}` : ""}
                  </p>
                </div>
                <div className="flex items-center gap-4">
                  <span className="mono text-[11px] text-gold-deep">
                    {formatAlexCompact(job.total_paid)} ALEX earned
                  </span>
                  <QuietButton onClick={() => navigate(`/business/${job.business_id}`)}>View</QuietButton>
                </div>
              </div>
            ))}
          </div>
        )}
        {(employment?.history || []).length > 0 && (
          <div className="mt-6">
            <p className="eyebrow mb-3">Employment history</p>
            <div className="space-y-1">
              {employment.history.map((job) => (
                <div key={job.member_id} className="flex items-center justify-between gap-3 py-2">
                  <span className="truncate text-xs text-slate-400">{job.business_name}</span>
                  <span className="mono text-[10px] uppercase tracking-[0.14em] text-slate-500">
                    {job.role_label} · {job.status}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}
      </Panel>

      {(mine?.owned || []).length > 0 && (
        <p className="px-2 text-[11px] text-slate-500">
          <Building2 className="mr-1 inline h-3 w-3" />
          Alexander businesses are fictional digital organizations. ALEX is a virtual game currency.
        </p>
      )}
    </div>
  );
}
