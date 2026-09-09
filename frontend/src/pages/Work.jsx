import React, { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Search } from "lucide-react";
import { Panel, PanelHeading } from "@/components/alexander/Panel";
import { EmptyState, ErrorState, InlineLoader } from "@/components/alexander/States";
import {
  GoldButton, QuietButton, SectionHeading, StatTile, WorkCard,
} from "@/components/alexander/WorkCards";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { api, apiMessage } from "@/lib/api";
import { formatAlex, formatAlexCompact, formatRelative } from "@/lib/format";
import { cn } from "@/lib/utils";
import { toast } from "sonner";

const TABS = [
  { id: "market", label: "Work Market" },
  { id: "mine", label: "My Work" },
  { id: "create", label: "Post Work" },
];
const TYPES = ["ALL", "TASK", "FREELANCE", "PROJECT", "CONTRACT"];

export default function Work() {
  const [params, setParams] = useSearchParams();
  const tab = TABS.some((t) => t.id === params.get("tab")) ? params.get("tab") : "market";

  const [market, setMarket] = useState(null);
  const [mine, setMine] = useState(null);
  const [detail, setDetail] = useState(null);
  const [query, setQuery] = useState("");
  const [type, setType] = useState("ALL");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [form, setForm] = useState({
    work_type: "TASK", title: "", description: "", reward: "", duration_days: 7, skills: "",
  });

  const setTab = (next) => {
    const updated = new URLSearchParams(params);
    updated.set("tab", next);
    setParams(updated, { replace: true });
    setDetail(null);
  };

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      if (tab === "mine") {
        const { data } = await api.get("/work/mine");
        setMine(data);
      } else if (tab === "market") {
        const { data } = await api.get("/work/listings", {
          params: { q: query || undefined, work_type: type === "ALL" ? undefined : type },
        });
        setMarket(data);
      }
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setLoading(false);
    }
  }, [tab, query, type]);

  useEffect(() => { load(); }, [load]);

  const open = async (listing) => {
    try {
      const { data } = await api.get(`/work/listings/${listing.listing_id}`);
      setDetail(data);
    } catch (err) {
      toast.error(apiMessage(err));
    }
  };

  const act = async (request, message) => {
    setBusy(true);
    try {
      await request();
      toast.success(message);
      setDetail(null);
      await load();
    } catch (err) {
      toast.error(apiMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const createWork = async (event) => {
    event.preventDefault();
    setBusy(true);
    try {
      await api.post("/work/listings", {
        work_type: form.work_type,
        title: form.title,
        description: form.description || undefined,
        reward: form.reward,
        duration_days: Number(form.duration_days) || 7,
        skills: form.skills.split(",").map((s) => s.trim().toUpperCase().replace(/\s+/g, "_"))
          .filter(Boolean),
      });
      toast.success("Work posted to the Alexander work market.");
      setForm({ work_type: "TASK", title: "", description: "", reward: "", duration_days: 7,
        skills: "" });
      setTab("mine");
    } catch (err) {
      toast.error(apiMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div data-testid="work-page" className="space-y-8">
      <section>
        <p className="eyebrow mb-3">Digital economy</p>
        <h1 className="display text-3xl text-slate-100 sm:text-4xl">Work</h1>
        <p className="mt-3 max-w-2xl text-sm leading-relaxed text-slate-500">
          Deliver digital work for other citizens, or commission theirs. Rewards are held in escrow
          and settle in ALEX through the Alexander economy the moment work is approved.
        </p>
      </section>

      <nav aria-label="Work sections" className="flex flex-wrap gap-2">
        {TABS.map((item) => (
          <button key={item.id} type="button" onClick={() => setTab(item.id)}
            data-testid={`work-tab-${item.id}`} aria-pressed={tab === item.id}
            className={cn(
              "mono rounded-full border px-4 py-2 text-[10px] font-semibold uppercase tracking-[0.18em] transition-colors",
              tab === item.id ? "border-gold/60 bg-gold/[0.1] text-gold-deep"
                : "border-white/10 text-slate-500 hover:border-gold/30 hover:text-slate-300"
            )}>
            {item.label}
          </button>
        ))}
      </nav>

      {loading && <InlineLoader label="Reading the work market…" />}
      {!loading && error && <ErrorState message={error} onRetry={load} testId="work-error" />}

      {!loading && !error && tab === "market" && (
        <div className="space-y-6">
          <form className="flex flex-wrap gap-3"
            onSubmit={(event) => { event.preventDefault(); load(); }}>
            <div className="relative min-w-[220px] flex-1">
              <Search className="absolute left-4 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500"
                aria-hidden="true" />
              <Input value={query} onChange={(e) => setQuery(e.target.value)} maxLength={60}
                placeholder="Search digital work" aria-label="Search work"
                data-testid="work-search-input" className="h-11 pl-11" />
            </div>
            <GoldButton type="submit" data-testid="work-search-button">Search</GoldButton>
          </form>

          <div className="flex flex-wrap gap-2">
            {TYPES.map((option) => (
              <button key={option} type="button" onClick={() => setType(option)}
                data-testid={`work-type-${option}`} aria-pressed={type === option}
                className={cn(
                  "mono rounded-full border px-3.5 py-1.5 text-[10px] uppercase tracking-[0.16em]",
                  type === option ? "border-gold/60 text-gold-deep"
                    : "border-white/10 text-slate-500 hover:text-slate-300"
                )}>
                {option.toLowerCase()}
              </button>
            ))}
          </div>

          {market?.items?.length ? (
            <div className="grid grid-cols-1 gap-6 md:grid-cols-2 xl:grid-cols-3"
              data-testid="work-market-grid">
              {market.items.map((listing) => (
                <WorkCard key={listing.listing_id} listing={listing} onOpen={open} />
              ))}
            </div>
          ) : (
            <EmptyState title="No work is open right now."
              message="Post your own opportunity and let other citizens apply."
              testId="work-market-empty" />
          )}
        </div>
      )}

      {!loading && !error && tab === "mine" && mine && (
        <div className="space-y-8" data-testid="work-mine">
          <section className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            <StatTile label="Active" value={mine.summary.active_count} />
            <StatTile label="Applications" value={mine.summary.application_count} />
            <StatTile label="Completed" value={mine.summary.completed_count} />
            <StatTile label="Lifetime earnings" accent
              value={`${formatAlexCompact(mine.summary.lifetime_earnings)} ALEX`}
              hint={mine.summary.reputation?.rating
                ? `${mine.summary.reputation.rating} / 5 from ${mine.summary.reputation.reviews} reviews`
                : "No reviews yet"} />
          </section>

          <Panel className="rounded-2xl" testId="work-active-card">
            <PanelHeading eyebrow="In progress" title="Current engagements" />
            {mine.active.length ? (
              <ul className="space-y-4">
                {mine.active.map((order) => (
                  <li key={order.work_order_id}
                    className="flex flex-wrap items-center gap-4 border-b border-white/[0.07] pb-4"
                    data-testid={`work-order-${order.work_order_id}`}>
                    <div className="min-w-0 flex-1">
                      <p className="text-sm text-slate-200">{order.title}</p>
                      <p className="mono mt-1 text-[10px] uppercase tracking-[0.14em] text-slate-500">
                        {order.role} · {order.status} · {formatAlexCompact(order.reward)} ALEX
                      </p>
                    </div>
                    {order.role === "WORKER" && order.status !== "SUBMITTED" && (
                      <SubmitBox orderId={order.work_order_id} busy={busy} onDone={load} />
                    )}
                    {order.role === "EMPLOYER" && order.status === "SUBMITTED" && (
                      <div className="flex gap-2">
                        <GoldButton disabled={busy}
                          data-testid={`work-approve-${order.work_order_id}`}
                          onClick={() => act(
                            () => api.post(`/work/orders/${order.work_order_id}/approve`),
                            "Work approved and paid in ALEX.")}>
                          Approve &amp; pay
                        </GoldButton>
                        <QuietButton disabled={busy}
                          onClick={() => act(
                            () => api.post(`/work/orders/${order.work_order_id}/reject`, {}),
                            "Revisions requested.")}>
                          Request changes
                        </QuietButton>
                      </div>
                    )}
                    <QuietButton disabled={busy}
                      onClick={() => act(
                        () => api.post(`/work/orders/${order.work_order_id}/cancel`),
                        "Engagement cancelled and escrow returned.")}>
                      Cancel
                    </QuietButton>
                  </li>
                ))}
              </ul>
            ) : (
              <EmptyState title="No active engagements." testId="work-active-empty" />
            )}
          </Panel>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <Panel className="rounded-2xl" testId="work-applications-card">
              <PanelHeading eyebrow="Applications" title="Where you applied" />
              {mine.applications.length ? (
                <ul className="space-y-3">
                  {mine.applications.map((application) => (
                    <li key={application.application_id}
                      className="flex items-center justify-between gap-3 border-b border-white/[0.07] pb-2.5">
                      <div className="min-w-0">
                        <p className="truncate text-sm text-slate-200">{application.title}</p>
                        <p className="mono text-[10px] uppercase tracking-[0.14em] text-slate-500">
                          {application.status} · {formatRelative(application.created_at)}
                        </p>
                      </div>
                      {application.status === "APPLIED" && (
                        <QuietButton disabled={busy}
                          onClick={() => act(
                            () => api.post(
                              `/work/applications/${application.application_id}/withdraw`),
                            "Application withdrawn.")}>
                          Withdraw
                        </QuietButton>
                      )}
                    </li>
                  ))}
                </ul>
              ) : (
                <EmptyState title="No applications yet." testId="work-applications-empty" />
              )}
            </Panel>

            <Panel className="rounded-2xl" testId="work-created-card">
              <PanelHeading eyebrow="Commissioned" title="Work you posted" />
              {mine.created.length ? (
                <ul className="space-y-3">
                  {mine.created.map((listing) => (
                    <li key={listing.listing_id}
                      className="flex items-center justify-between gap-3 border-b border-white/[0.07] pb-2.5">
                      <div className="min-w-0">
                        <p className="truncate text-sm text-slate-200">{listing.title}</p>
                        <p className="mono text-[10px] uppercase tracking-[0.14em] text-slate-500">
                          {listing.status} · {listing.applications} applicants
                        </p>
                      </div>
                      <QuietButton onClick={() => open(listing)}>Manage</QuietButton>
                    </li>
                  ))}
                </ul>
              ) : (
                <EmptyState title="You have not posted work yet." testId="work-created-empty" />
              )}
            </Panel>
          </div>

          {mine.reviews?.length > 0 && (
            <Panel className="rounded-2xl" testId="work-reviews-card">
              <PanelHeading eyebrow="Reputation" title="What citizens said" />
              <ul className="space-y-3">
                {mine.reviews.map((review, index) => (
                  <li key={index} className="border-b border-white/[0.07] pb-2.5">
                    <p className="mono text-[11px] text-gold-deep">
                      {"★".repeat(review.rating)}{"☆".repeat(5 - review.rating)}
                      <span className="ml-2 text-slate-500">{review.reviewer_alexander_id}</span>
                    </p>
                    {review.comment && (
                      <p className="mt-1 text-xs text-slate-400">{review.comment}</p>
                    )}
                  </li>
                ))}
              </ul>
            </Panel>
          )}
        </div>
      )}

      {tab === "create" && (
        <Panel className="max-w-2xl rounded-2xl" testId="work-create-card">
          <SectionHeading eyebrow="Commission" title="Post digital work" />
          <form onSubmit={createWork} className="space-y-5">
            <div className="flex flex-wrap gap-2">
              {TYPES.slice(1).map((option) => (
                <button key={option} type="button"
                  onClick={() => setForm((f) => ({ ...f, work_type: option }))}
                  data-testid={`work-form-type-${option}`}
                  aria-pressed={form.work_type === option}
                  className={cn(
                    "mono rounded-full border px-3.5 py-1.5 text-[10px] uppercase tracking-[0.16em]",
                    form.work_type === option ? "border-gold/60 text-gold-deep"
                      : "border-white/10 text-slate-500"
                  )}>
                  {option.toLowerCase()}
                </button>
              ))}
            </div>
            <div className="space-y-2">
              <Label htmlFor="work-title" className="eyebrow">Title</Label>
              <Input id="work-title" value={form.title} maxLength={120} required
                data-testid="work-form-title"
                onChange={(e) => setForm((f) => ({ ...f, title: e.target.value }))}
                className="h-11" />
            </div>
            <div className="space-y-2">
              <Label htmlFor="work-description" className="eyebrow">Brief</Label>
              <Textarea id="work-description" value={form.description} maxLength={2000}
                data-testid="work-form-description"
                onChange={(e) => setForm((f) => ({ ...f, description: e.target.value }))}
                className="min-h-[110px]" />
            </div>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="space-y-2">
                <Label htmlFor="work-reward" className="eyebrow">Reward in ALEX</Label>
                <Input id="work-reward" value={form.reward} required inputMode="numeric"
                  data-testid="work-form-reward" placeholder="500000"
                  onChange={(e) => setForm((f) => ({ ...f, reward: e.target.value }))}
                  className="h-11" />
                {form.reward && (
                  <p className="mono text-[10px] text-slate-500">
                    {formatAlex(form.reward.replace(/\D/g, "") || 0)} ALEX held in escrow
                  </p>
                )}
              </div>
              <div className="space-y-2">
                <Label htmlFor="work-duration" className="eyebrow">Duration (days)</Label>
                <Input id="work-duration" type="number" min={1} max={365}
                  value={form.duration_days} data-testid="work-form-duration"
                  onChange={(e) => setForm((f) => ({ ...f, duration_days: e.target.value }))}
                  className="h-11" />
              </div>
            </div>
            <div className="space-y-2">
              <Label htmlFor="work-skills" className="eyebrow">Skills (comma separated)</Label>
              <Input id="work-skills" value={form.skills} data-testid="work-form-skills"
                placeholder="software development, ui ux"
                onChange={(e) => setForm((f) => ({ ...f, skills: e.target.value }))}
                className="h-11" />
            </div>
            <GoldButton type="submit" disabled={busy} data-testid="work-form-submit"
              className="w-full sm:w-auto">
              {busy ? "Posting…" : "Post work"}
            </GoldButton>
          </form>
        </Panel>
      )}

      {detail && (
        <Panel className="rounded-2xl" testId="work-detail-card">
          <SectionHeading eyebrow={detail.work_type} title={detail.title}
            action={<QuietButton onClick={() => setDetail(null)}>Close</QuietButton>} />
          <p className="text-sm leading-relaxed text-slate-400">{detail.description}</p>
          <div className="mt-5 grid grid-cols-2 gap-4 sm:grid-cols-4">
            <StatTile label="Reward" accent value={`${formatAlexCompact(detail.reward)} ALEX`} />
            <StatTile label="Duration" value={`${detail.duration_days} days`} />
            <StatTile label="Location" value={detail.remote ? "Remote" : detail.city} />
            <StatTile label="Applicants" value={detail.applications} />
          </div>

          {!detail.is_mine && !detail.my_application_status && detail.status === "OPEN" && (
            <GoldButton disabled={busy} data-testid="work-apply-button" className="mt-6"
              onClick={() => act(
                () => api.post(`/work/listings/${detail.listing_id}/apply`, {}),
                "Application sent.")}>
              Apply for this work
            </GoldButton>
          )}

          {detail.is_mine && detail.applicants?.length > 0 && (
            <div className="mt-6">
              <p className="eyebrow mb-3">Applicants</p>
              <ul className="space-y-3">
                {detail.applicants.map((applicant) => (
                  <li key={applicant.application_id}
                    className="flex flex-wrap items-center gap-3 border-b border-white/[0.07] pb-3">
                    <div className="min-w-0 flex-1">
                      <p className="mono text-xs text-gold-light">{applicant.alexander_id}</p>
                      <p className="text-[11px] text-slate-500">
                        {applicant.reputation?.rating
                          ? `${applicant.reputation.rating} / 5 · ${applicant.reputation.completed} completed`
                          : "New to the work market"}
                      </p>
                      {applicant.message && (
                        <p className="mt-1 text-xs text-slate-400">{applicant.message}</p>
                      )}
                    </div>
                    {applicant.status === "APPLIED" && (
                      <GoldButton disabled={busy}
                        data-testid={`work-accept-${applicant.application_id}`}
                        onClick={() => act(
                          () => api.post(
                            `/work/applications/${applicant.application_id}/accept`),
                          "Worker selected. Reward locked in escrow.")}>
                        Select &amp; escrow
                      </GoldButton>
                    )}
                    {applicant.status !== "APPLIED" && (
                      <span className="mono text-[10px] uppercase tracking-[0.14em] text-slate-500">
                        {applicant.status}
                      </span>
                    )}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </Panel>
      )}
    </div>
  );
}

function SubmitBox({ orderId, busy, onDone }) {
  const [open, setOpen] = useState(false);
  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);

  const submit = async () => {
    setSending(true);
    try {
      await api.post(`/work/orders/${orderId}/submit`, { submission: text });
      toast.success("Work submitted for approval.");
      setOpen(false);
      setText("");
      await onDone?.();
    } catch (err) {
      toast.error(apiMessage(err));
    } finally {
      setSending(false);
    }
  };

  if (!open) {
    return (
      <QuietButton onClick={() => setOpen(true)} disabled={busy}
        data-testid={`work-submit-open-${orderId}`}>
        Deliver work
      </QuietButton>
    );
  }
  return (
    <div className="w-full space-y-2">
      <Textarea value={text} onChange={(e) => setText(e.target.value)} maxLength={4000}
        placeholder="Describe your delivery and include any reference links…"
        aria-label="Work submission" data-testid={`work-submit-input-${orderId}`}
        className="min-h-[80px]" />
      <div className="flex gap-2">
        <GoldButton onClick={submit} disabled={sending || !text.trim()}
          data-testid={`work-submit-${orderId}`}>
          {sending ? "Submitting…" : "Submit"}
        </GoldButton>
        <QuietButton onClick={() => setOpen(false)}>Cancel</QuietButton>
      </div>
    </div>
  );
}
