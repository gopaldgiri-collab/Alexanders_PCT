import React, { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router-dom";
import { Briefcase, Package, Users } from "lucide-react";
import { toast } from "sonner";
import { Panel, PanelHeading } from "@/components/alexander/Panel";
import { EmptyState, ErrorState, InlineLoader } from "@/components/alexander/States";
import { GoldButton, QuietButton, SectionHeading, StatTile } from "@/components/alexander/WorkCards";
import {
  BusinessLogoMark, BusinessTierBadge, FinanceTile, MemberRow, OwnershipTable, ReputationMeter,
} from "@/components/alexander/BusinessCards";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { api, apiMessage } from "@/lib/api";
import { formatAlex, formatAlexCompact, formatDate } from "@/lib/format";
import { cn } from "@/lib/utils";

const TABS = [
  { id: "overview", label: "Overview" },
  { id: "team", label: "Team" },
  { id: "work", label: "Work" },
  { id: "products", label: "Products" },
  { id: "finance", label: "Finance" },
  { id: "ownership", label: "Ownership" },
  { id: "profile", label: "Profile" },
];

export default function BusinessDashboard() {
  const { businessId } = useParams();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const tab = TABS.some((t) => t.id === params.get("tab")) ? params.get("tab") : "overview";

  const [data, setData] = useState(null);
  const [finance, setFinance] = useState(null);
  const [preview, setPreview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const [jobForm, setJobForm] = useState({
    work_type: "PROJECT", title: "", description: "", reward: "", duration_days: 14, skills: "",
  });
  const [inviteForm, setInviteForm] = useState({ alexander_id: "", role: "EMPLOYEE", title: "", salary: "" });
  const [moneyForm, setMoneyForm] = useState({ capital: "", distribute: "", expense: "", category: "OPERATIONS" });
  const [productForm, setProductForm] = useState({ title: "", description: "", product_type: "SOFTWARE", price: "" });
  const [profileForm, setProfileForm] = useState({ tagline: "", description: "", story: "" });
  const [ownerForm, setOwnerForm] = useState({ alexander_id: "", units: 1000, transfer_to: "" });

  const setTab = (next) => {
    const updated = new URLSearchParams(params);
    updated.set("tab", next);
    setParams(updated, { replace: true });
  };

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const { data: dashboard } = await api.get(`/businesses/${businessId}/dashboard`);
      setData(dashboard);
      setProfileForm({
        tagline: dashboard.business?.tagline || "",
        description: dashboard.business?.description || "",
        story: dashboard.business?.story || "",
      });
      if ((dashboard.permissions || []).includes("VIEW_FINANCE")) {
        const { data: financeData } = await api.get(`/businesses/${businessId}/finance`);
        setFinance(financeData);
      }
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setLoading(false);
    }
  }, [businessId]);

  useEffect(() => { load(); }, [load]);

  const act = async (fn, message) => {
    setBusy(true);
    try {
      await fn();
      if (message) toast.success(message);
      await load();
    } catch (err) {
      toast.error(apiMessage(err));
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <InlineLoader label="Opening the command console…" />;
  if (error) return <ErrorState message={error} onRetry={load} />;
  if (!data) return null;

  const business = data.business;
  const can = (permission) => (data.permissions || []).includes(permission);
  const metrics = data.metrics || {};

  return (
    <div className="space-y-6" data-testid="business-dashboard">
      <Panel>
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="flex min-w-0 items-start gap-4">
            <BusinessLogoMark business={business} size="lg" />
            <div className="min-w-0">
              <h1 className="display truncate text-2xl text-slate-100">{business.name}</h1>
              <p className="mono mt-1 text-[11px] uppercase tracking-[0.16em] text-slate-500">
                {business.business_code} · {business.status} · {business.headquarters?.city || "Remote"}
              </p>
              <div className="mt-3 flex flex-wrap items-center gap-2">
                <BusinessTierBadge level={business.level} label={business.level_label} />
                <span className="mono rounded-full border border-white/[0.10] px-2 py-0.5 text-[10px] uppercase tracking-[0.14em] text-slate-400">
                  {business.my_role}
                </span>
              </div>
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <QuietButton onClick={() => navigate(`/business/${businessId}`)}>Public profile</QuietButton>
            {business.status === "DRAFT" && (
              <GoldButton disabled={busy} data-testid="launch-business"
                onClick={() => act(() => api.post(`/businesses/${businessId}/activate`), "Business launched.")}>
                Launch business
              </GoldButton>
            )}
            {business.status === "ACTIVE" && can("MANAGE_SETTINGS") && (
              <QuietButton disabled={busy}
                onClick={() => act(() => api.patch(`/businesses/${businessId}/status`, { status: "PAUSED" }), "Business paused.")}>
                Pause
              </QuietButton>
            )}
            {business.status === "PAUSED" && can("MANAGE_SETTINGS") && (
              <GoldButton disabled={busy}
                onClick={() => act(() => api.patch(`/businesses/${businessId}/status`, { status: "ACTIVE" }), "Business active.")}>
                Reactivate
              </GoldButton>
            )}
          </div>
        </div>

        <div className="mt-6 flex flex-wrap gap-2">
          {TABS.map((item) => (
            <button key={item.id} type="button" onClick={() => setTab(item.id)}
              data-testid={`tab-${item.id}`}
              className={cn("mono rounded-full border px-4 py-2 text-[10px] uppercase tracking-[0.14em] transition-colors",
                tab === item.id ? "border-gold/50 text-gold-deep" : "border-white/[0.10] text-slate-400 hover:border-gold/30")}>
              {item.label}
            </button>
          ))}
        </div>
      </Panel>

      {tab === "overview" && (
        <>
          <Panel>
            <SectionHeading eyebrow="Command" title="Business overview" />
            <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
              <StatTile label="Level" value={`${metrics.level} · ${metrics.level_label}`} accent />
              <StatTile label="Reputation" value={metrics.reputation} />
              <StatTile label="Team" value={metrics.employees} />
              <StatTile label="Open opportunities" value={metrics.open_opportunities} />
              <StatTile label="Completed work" value={metrics.completed_work} />
              <StatTile label="Products" value={metrics.products} />
              <StatTile label="Product sales" value={metrics.product_sales} />
              <StatTile label="Estimated value"
                value={`${formatAlexCompact(metrics.estimated_value)} ALEX`} accent
                hint="Alexander Estimated Business Value" />
            </div>
            <div className="mt-6 grid gap-6 sm:grid-cols-2">
              <ReputationMeter score={metrics.reputation ?? 0} />
              <div className="space-y-1.5">
                <div className="flex items-baseline justify-between gap-3">
                  <span className="eyebrow">Progress to next level</span>
                  <span className="mono text-[11px] text-gold-deep">
                    {metrics.level_progress?.next_label || "Maximum"}
                  </span>
                </div>
                <div className="progress-track h-1.5 w-full overflow-hidden rounded-full">
                  <div className="progress-fill h-full rounded-full transition-all duration-500"
                    style={{ width: `${metrics.level_progress?.percent ?? 0}%` }} />
                </div>
              </div>
            </div>
          </Panel>
          <Panel>
            <SectionHeading eyebrow="History" title="Business events" />
            <div className="space-y-1">
              {(data.events || []).map((event) => (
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
        </>
      )}

      {tab === "team" && (
        <>
          {can("MANAGE_MEMBERS") && (
            <Panel>
              <SectionHeading eyebrow="Hiring" title="Invite a citizen" />
              <div className="grid gap-3 sm:grid-cols-4">
                <div className="sm:col-span-2">
                  <Label htmlFor="invite-id">Alexander ID</Label>
                  <Input id="invite-id" value={inviteForm.alexander_id}
                    onChange={(e) => setInviteForm({ ...inviteForm, alexander_id: e.target.value })}
                    placeholder="Alexander_G_21" data-testid="invite-alexander-id" />
                </div>
                <div>
                  <Label htmlFor="invite-role">Role</Label>
                  <select id="invite-role" value={inviteForm.role}
                    onChange={(e) => setInviteForm({ ...inviteForm, role: e.target.value })}
                    className="mt-1 w-full rounded-md border border-white/[0.10] bg-white/[0.02] px-3 py-2 text-sm text-slate-200">
                    {(data.team?.roles || []).filter((r) => r.role !== "FOUNDER").map((role) => (
                      <option key={role.role} value={role.role}>{role.label}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <Label htmlFor="invite-salary">Salary per run</Label>
                  <Input id="invite-salary" value={inviteForm.salary} inputMode="numeric"
                    onChange={(e) => setInviteForm({ ...inviteForm, salary: e.target.value })} />
                </div>
              </div>
              <div className="mt-4">
                <GoldButton disabled={busy || !inviteForm.alexander_id} data-testid="send-invite"
                  onClick={() => act(() => api.post(`/businesses/${businessId}/invites`, {
                    alexander_id: inviteForm.alexander_id.trim(),
                    role: inviteForm.role,
                    title: inviteForm.title || undefined,
                    salary: inviteForm.salary || undefined,
                  }), "Invitation sent.")}>
                  Send invitation
                </GoldButton>
              </div>
            </Panel>
          )}
          <Panel>
            <SectionHeading eyebrow="People" title="Team" />
            {(data.team?.items || []).length === 0 ? (
              <EmptyState title="No team yet" icon={Users} message="Invite citizens to build your organization." />
            ) : (
              <div className="space-y-1">
                {data.team.items.map((member) => (
                  <MemberRow key={member.member_id} member={member}
                    actions={can("MANAGE_MEMBERS") && member.role !== "FOUNDER" ? (
                      <QuietButton disabled={busy}
                        onClick={() => act(() => api.delete(`/businesses/${businessId}/members/${member.member_id}`), "Employment ended.")}>
                        Remove
                      </QuietButton>
                    ) : null} />
                ))}
              </div>
            )}
            {(data.team?.invited || []).length > 0 && (
              <div className="mt-6">
                <p className="eyebrow mb-3">Pending invitations</p>
                {data.team.invited.map((member) => <MemberRow key={member.member_id} member={member} />)}
              </div>
            )}
          </Panel>
        </>
      )}

      {tab === "work" && (
        <>
          {can("MANAGE_WORK") && (
            <Panel>
              <SectionHeading eyebrow="Work Market" title="Post an opportunity" />
              <div className="grid gap-3 sm:grid-cols-2">
                <div className="sm:col-span-2">
                  <Label htmlFor="job-title">Role title</Label>
                  <Input id="job-title" value={jobForm.title}
                    onChange={(e) => setJobForm({ ...jobForm, title: e.target.value })}
                    placeholder="Senior React Developer" data-testid="job-title-input" />
                </div>
                <div>
                  <Label htmlFor="job-type">Engagement type</Label>
                  <select id="job-type" value={jobForm.work_type}
                    onChange={(e) => setJobForm({ ...jobForm, work_type: e.target.value })}
                    className="mt-1 w-full rounded-md border border-white/[0.10] bg-white/[0.02] px-3 py-2 text-sm text-slate-200">
                    {["TASK", "FREELANCE", "PROJECT", "CONTRACT"].map((type) => (
                      <option key={type} value={type}>{type}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <Label htmlFor="job-reward">Reward (ALEX)</Label>
                  <Input id="job-reward" value={jobForm.reward} inputMode="numeric"
                    onChange={(e) => setJobForm({ ...jobForm, reward: e.target.value })}
                    data-testid="job-reward-input" />
                </div>
                <div className="sm:col-span-2">
                  <Label htmlFor="job-description">What needs doing?</Label>
                  <Textarea id="job-description" rows={3} value={jobForm.description}
                    onChange={(e) => setJobForm({ ...jobForm, description: e.target.value })} />
                </div>
              </div>
              <p className="mt-3 text-[11px] text-slate-500">
                Escrow is locked from the business treasury when you accept a citizen, through the
                existing Alexander economy.
              </p>
              <div className="mt-4">
                <GoldButton disabled={busy || !jobForm.title || !jobForm.reward} data-testid="post-job"
                  onClick={() => act(() => api.post(`/businesses/${businessId}/jobs`, {
                    work_type: jobForm.work_type,
                    title: jobForm.title.trim(),
                    description: jobForm.description.trim() || undefined,
                    reward: jobForm.reward,
                    duration_days: Number(jobForm.duration_days) || 14,
                    skills: jobForm.skills ? jobForm.skills.split(",").map((s) => s.trim()) : [],
                  }), "Opportunity published.")}>
                  Publish opportunity
                </GoldButton>
              </div>
            </Panel>
          )}

          <Panel>
            <SectionHeading eyebrow="Applications" title="Citizens who applied" />
            {(data.work?.applications || []).length === 0 ? (
              <EmptyState title="No applications yet" icon={Briefcase}
                message="Applications from the Work Market appear here." />
            ) : (
              <div className="space-y-1">
                {data.work.applications.map((application) => (
                  <div key={application.application_id}
                    className="flex flex-wrap items-center justify-between gap-3 border-b border-white/[0.06] py-3 last:border-0">
                    <div className="min-w-0">
                      <p className="mono truncate text-sm text-slate-200">{application.worker_alexander_id}</p>
                      <p className="mono mt-0.5 truncate text-[10px] uppercase tracking-[0.16em] text-slate-500">
                        {application.listing_title}
                      </p>
                      {application.message && <p className="mt-1 text-xs text-slate-400">{application.message}</p>}
                    </div>
                    {can("MANAGE_WORK") && (
                      <GoldButton disabled={busy} data-testid={`hire-${application.application_id}`}
                        onClick={() => act(() => api.post(`/work/applications/${application.application_id}/accept`), "Citizen hired — escrow locked.")}>
                        Hire
                      </GoldButton>
                    )}
                  </div>
                ))}
              </div>
            )}
          </Panel>

          <Panel>
            <SectionHeading eyebrow="Engagements" title="Work in progress" />
            {(data.work?.orders || []).length === 0 ? (
              <EmptyState title="No engagements yet" icon={Briefcase} message="Hire a citizen to begin." />
            ) : (
              <div className="space-y-1">
                {data.work.orders.map((order) => (
                  <div key={order.work_order_id}
                    className="flex flex-wrap items-center justify-between gap-3 border-b border-white/[0.06] py-3 last:border-0">
                    <div className="min-w-0">
                      <p className="truncate text-sm text-slate-200">{order.title}</p>
                      <p className="mono mt-0.5 text-[10px] uppercase tracking-[0.16em] text-slate-500">
                        {order.status} · {formatAlexCompact(order.reward)} ALEX
                      </p>
                    </div>
                    {order.status === "SUBMITTED" && can("APPROVE_WORK") && (
                      <div className="flex gap-2">
                        <GoldButton disabled={busy} data-testid={`approve-${order.work_order_id}`}
                          onClick={() => act(() => api.post(`/work/orders/${order.work_order_id}/approve`), "Work approved and paid.")}>
                          Approve & pay
                        </GoldButton>
                        <QuietButton disabled={busy}
                          onClick={() => act(() => api.post(`/work/orders/${order.work_order_id}/reject`, { reason: "Revisions requested" }), "Revisions requested.")}>
                          Request changes
                        </QuietButton>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </Panel>
        </>
      )}

      {tab === "products" && (
        <>
          {can("MANAGE_PRODUCTS") && (
            <Panel>
              <SectionHeading eyebrow="Creation" title="Create a business product" />
              <div className="grid gap-3 sm:grid-cols-2">
                <div className="sm:col-span-2">
                  <Label htmlFor="product-title">Product title</Label>
                  <Input id="product-title" value={productForm.title}
                    onChange={(e) => setProductForm({ ...productForm, title: e.target.value })}
                    data-testid="product-title-input" />
                </div>
                <div>
                  <Label htmlFor="product-type">Type</Label>
                  <select id="product-type" value={productForm.product_type}
                    onChange={(e) => setProductForm({ ...productForm, product_type: e.target.value })}
                    className="mt-1 w-full rounded-md border border-white/[0.10] bg-white/[0.02] px-3 py-2 text-sm text-slate-200">
                    {["SOFTWARE", "TEMPLATE", "DESIGN", "DOCUMENT", "COURSE", "TOOL", "GAME", "EXPERIENCE", "OTHER"].map((type) => (
                      <option key={type} value={type}>{type}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <Label htmlFor="product-price">Price (ALEX)</Label>
                  <Input id="product-price" value={productForm.price} inputMode="numeric"
                    onChange={(e) => setProductForm({ ...productForm, price: e.target.value })} />
                </div>
                <div className="sm:col-span-2">
                  <Label htmlFor="product-description">Description</Label>
                  <Textarea id="product-description" rows={3} value={productForm.description}
                    onChange={(e) => setProductForm({ ...productForm, description: e.target.value })} />
                </div>
              </div>
              <p className="mt-3 text-[11px] text-slate-500">
                Products are metadata and version records. Alexander never executes product content.
              </p>
              <div className="mt-4">
                <GoldButton disabled={busy || !productForm.title} data-testid="create-product"
                  onClick={() => act(() => api.post(`/businesses/${businessId}/products`, {
                    title: productForm.title.trim(),
                    description: productForm.description.trim() || undefined,
                    product_type: productForm.product_type,
                    price: productForm.price || "0",
                  }), "Product created as a draft.")}>
                  Create product
                </GoldButton>
              </div>
            </Panel>
          )}
          <Panel>
            <SectionHeading eyebrow="Catalogue" title="Business products" />
            {(data.products || []).length === 0 ? (
              <EmptyState title="No products yet" icon={Package} message="Create your first business product." />
            ) : (
              <div className="space-y-1">
                {data.products.map((product) => (
                  <div key={product.product_id}
                    className="flex flex-wrap items-center justify-between gap-3 border-b border-white/[0.06] py-3 last:border-0">
                    <div className="min-w-0">
                      <p className="truncate text-sm text-slate-200">{product.title}</p>
                      <p className="mono mt-0.5 text-[10px] uppercase tracking-[0.16em] text-slate-500">
                        {product.status} · {product.product_type} · {formatAlexCompact(product.price)} ALEX
                        {product.sales_count ? ` · ${product.sales_count} sold` : ""}
                      </p>
                    </div>
                    {product.status !== "PUBLISHED" && can("MANAGE_PRODUCTS") && (
                      <GoldButton disabled={busy} data-testid={`publish-${product.product_id}`}
                        onClick={() => act(() => api.put(`/products/${product.product_id}`, { status: "PUBLISHED" }), "Product published.")}>
                        Publish
                      </GoldButton>
                    )}
                  </div>
                ))}
              </div>
            )}
          </Panel>
        </>
      )}

      {tab === "finance" && (
        can("VIEW_FINANCE") ? (
          <>
            <Panel>
              <SectionHeading eyebrow="Treasury" title="Business finance" />
              <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
                <FinanceTile label="Treasury available" value={finance?.summary?.treasury?.available} accent
                  hint="Actual ALEX in the economy" testId="treasury-available" />
                <FinanceTile label="Locked in escrow" value={finance?.summary?.treasury?.locked} />
                <FinanceTile label="Capital contributed" value={finance?.summary?.capital_contributed} />
                <FinanceTile label="Revenue" value={finance?.summary?.revenue_total} />
                <FinanceTile label="Expenses" value={finance?.summary?.expense_total} />
                <FinanceTile label="Payroll paid" value={finance?.summary?.payroll_total} />
                <FinanceTile label="Distributions" value={finance?.summary?.distribution_total} />
                <FinanceTile label="Net activity" value={finance?.summary?.net_activity} />
              </div>
              <p className="mt-4 text-[11px] text-slate-500">{finance?.summary?.note}</p>
            </Panel>

            {can("SPEND_TREASURY") && (
              <Panel>
                <SectionHeading eyebrow="Capital" title="Fund, distribute and record expenses" />
                <div className="grid gap-4 sm:grid-cols-3">
                  <div>
                    <Label htmlFor="capital">Add capital (ALEX)</Label>
                    <Input id="capital" value={moneyForm.capital} inputMode="numeric"
                      onChange={(e) => setMoneyForm({ ...moneyForm, capital: e.target.value })}
                      data-testid="capital-input" />
                    <GoldButton className="mt-2 w-full" disabled={busy || !moneyForm.capital}
                      data-testid="add-capital"
                      onClick={() => act(() => api.post(`/businesses/${businessId}/finance/capital`, { amount: moneyForm.capital }), "Capital added to the treasury.")}>
                      Fund business
                    </GoldButton>
                  </div>
                  <div>
                    <Label htmlFor="distribute">Distribute to me (ALEX)</Label>
                    <Input id="distribute" value={moneyForm.distribute} inputMode="numeric"
                      onChange={(e) => setMoneyForm({ ...moneyForm, distribute: e.target.value })} />
                    <QuietButton className="mt-2 w-full" disabled={busy || !moneyForm.distribute}
                      onClick={() => act(() => api.post(`/businesses/${businessId}/finance/distribute`, { amount: moneyForm.distribute }), "Distribution paid.")}>
                      Distribute
                    </QuietButton>
                  </div>
                  <div>
                    <Label htmlFor="expense">Record expense (ALEX)</Label>
                    <Input id="expense" value={moneyForm.expense} inputMode="numeric"
                      onChange={(e) => setMoneyForm({ ...moneyForm, expense: e.target.value })} />
                    <QuietButton className="mt-2 w-full" disabled={busy || !moneyForm.expense}
                      onClick={() => act(() => api.post(`/businesses/${businessId}/finance/expense`, { amount: moneyForm.expense, category: moneyForm.category }), "Expense recorded.")}>
                      Record expense
                    </QuietButton>
                  </div>
                </div>
              </Panel>
            )}

            {can("RUN_PAYROLL") && (
              <Panel>
                <SectionHeading eyebrow="Payroll" title="Pay your team"
                  action={(
                    <QuietButton disabled={busy} data-testid="preview-payroll"
                      onClick={async () => {
                        setBusy(true);
                        try {
                          const { data: result } = await api.post(`/businesses/${businessId}/payroll/preview`, { member_ids: [] });
                          setPreview(result);
                        } catch (err) {
                          toast.error(apiMessage(err));
                        } finally {
                          setBusy(false);
                        }
                      }}>
                      Preview run
                    </QuietButton>
                  )} />
                {preview ? (
                  <div className="space-y-4">
                    <div className="grid gap-3 sm:grid-cols-3">
                      <StatTile label="Citizens to pay" value={preview.member_count} />
                      <StatTile label="Total" value={`${formatAlex(preview.total_amount)} ALEX`} accent />
                      <StatTile label="Treasury available" value={`${formatAlex(preview.treasury_available)} ALEX`} />
                    </div>
                    <div className="space-y-1">
                      {preview.members.map((member) => (
                        <div key={member.member_id} className="flex items-center justify-between gap-3 py-2">
                          <span className="mono text-sm text-slate-200">{member.alexander_id}</span>
                          <span className="mono text-[11px] text-gold-deep">{formatAlex(member.salary)} ALEX</span>
                        </div>
                      ))}
                    </div>
                    <GoldButton disabled={busy || !preview.member_count} data-testid="run-payroll"
                      onClick={() => act(async () => {
                        await api.post(`/businesses/${businessId}/payroll/run`, { member_ids: [] });
                        setPreview(null);
                      }, "Payroll processed through the Alexander economy.")}>
                      Run payroll
                    </GoldButton>
                  </div>
                ) : (
                  <p className="text-sm text-slate-400">
                    Preview a run to see who is paid, how much, and whether the treasury can cover it.
                  </p>
                )}
                {(finance?.payroll || []).length > 0 && (
                  <div className="mt-6">
                    <p className="eyebrow mb-3">Payroll history</p>
                    {finance.payroll.map((run) => (
                      <div key={run.run_id} className="flex items-center justify-between gap-3 py-2">
                        <span className="mono text-[11px] uppercase tracking-[0.14em] text-slate-500">
                          {formatDate(run.created_at)} · {run.status}
                        </span>
                        <span className="mono text-[11px] text-gold-deep">
                          {formatAlexCompact(run.paid_amount)} ALEX · {run.paid_count}/{run.member_count}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </Panel>
            )}

            <Panel>
              <SectionHeading eyebrow="Ledger" title="Business transactions" />
              {(finance?.records || []).length === 0 ? (
                <EmptyState title="No financial records yet"
                  message="Capital, revenue, payroll and expenses appear here with their ledger transaction." />
              ) : (
                <div className="space-y-1">
                  {finance.records.map((record) => (
                    <div key={record.record_id}
                      className="flex flex-wrap items-center justify-between gap-3 border-b border-white/[0.06] py-3 last:border-0">
                      <div className="min-w-0">
                        <p className="mono truncate text-[11px] uppercase tracking-[0.14em] text-slate-400">
                          {record.record_type.replaceAll("BUSINESS_", "").replaceAll("_", " ")}
                        </p>
                        <p className="mt-0.5 truncate text-xs text-slate-500">
                          {record.description}
                          {record.counterparty_alexander_id ? ` · ${record.counterparty_alexander_id}` : ""}
                        </p>
                      </div>
                      <span className={cn("mono text-sm", record.direction === "IN" ? "text-gold-deep" : "text-slate-300")}>
                        {record.direction === "IN" ? "+" : "−"}{formatAlexCompact(record.amount)}
                      </span>
                    </div>
                  ))}
                </div>
              )}
              <p className="mt-4 text-[11px] text-slate-500">{finance?.disclaimer}</p>
            </Panel>
          </>
        ) : (
          <Panel>
            <EmptyState title="Finance is restricted"
              message="Your role does not include access to business finance." />
          </Panel>
        )
      )}

      {tab === "ownership" && (
        <>
          <Panel>
            <SectionHeading eyebrow="Ownership" title="Fictional ownership units" />
            <OwnershipTable ownership={data.ownership} />
          </Panel>
          {data.ownership?.can_manage && (
            <Panel>
              <SectionHeading eyebrow="Co-founders" title="Grant ownership to a team member" />
              <div className="grid gap-3 sm:grid-cols-3">
                <div className="sm:col-span-2">
                  <Label htmlFor="grant-id">Alexander ID</Label>
                  <Input id="grant-id" value={ownerForm.alexander_id}
                    onChange={(e) => setOwnerForm({ ...ownerForm, alexander_id: e.target.value })} />
                </div>
                <div>
                  <Label htmlFor="grant-units">Units (of 10,000)</Label>
                  <Input id="grant-units" value={ownerForm.units} inputMode="numeric"
                    onChange={(e) => setOwnerForm({ ...ownerForm, units: e.target.value })} />
                </div>
              </div>
              <div className="mt-4">
                <GoldButton disabled={busy || !ownerForm.alexander_id}
                  onClick={() => act(() => api.post(`/businesses/${businessId}/ownership/grant`, {
                    alexander_id: ownerForm.alexander_id.trim(),
                    units: Number(ownerForm.units) || 1,
                  }), "Ownership granted.")}>
                  Grant ownership
                </GoldButton>
              </div>
            </Panel>
          )}
          {data.ownership?.can_transfer && (
            <Panel>
              <SectionHeading eyebrow="Succession" title="Transfer this business" />
              <p className="mb-4 text-sm text-slate-400">
                The recipient must accept. History, members, transactions and work records are all
                preserved.
              </p>
              <div className="max-w-sm">
                <Label htmlFor="transfer-id">Alexander ID</Label>
                <Input id="transfer-id" value={ownerForm.transfer_to}
                  onChange={(e) => setOwnerForm({ ...ownerForm, transfer_to: e.target.value })} />
              </div>
              <div className="mt-4">
                <QuietButton disabled={busy || !ownerForm.transfer_to}
                  onClick={() => act(() => api.post(`/businesses/${businessId}/ownership/transfer`, {
                    alexander_id: ownerForm.transfer_to.trim(), include_control: true,
                  }), "Transfer offered.")}>
                  Offer ownership transfer
                </QuietButton>
              </div>
            </Panel>
          )}
        </>
      )}

      {tab === "profile" && (
        <Panel>
          <PanelHeading eyebrow="Brand" title="Public profile"
            description="What citizens see when they discover your business." />
          <div className="space-y-4">
            <div>
              <Label htmlFor="edit-tagline">Tagline</Label>
              <Input id="edit-tagline" value={profileForm.tagline} maxLength={140}
                onChange={(e) => setProfileForm({ ...profileForm, tagline: e.target.value })} />
            </div>
            <div>
              <Label htmlFor="edit-description">Description</Label>
              <Textarea id="edit-description" rows={4} value={profileForm.description} maxLength={2000}
                onChange={(e) => setProfileForm({ ...profileForm, description: e.target.value })} />
            </div>
            <div>
              <Label htmlFor="edit-story">Story</Label>
              <Textarea id="edit-story" rows={4} value={profileForm.story} maxLength={4000}
                onChange={(e) => setProfileForm({ ...profileForm, story: e.target.value })} />
            </div>
            <div className="flex flex-wrap gap-2">
              <GoldButton disabled={busy || !can("EDIT_BUSINESS")} data-testid="save-profile"
                onClick={() => act(() => api.put(`/businesses/${businessId}`, {
                  tagline: profileForm.tagline,
                  description: profileForm.description,
                  story: profileForm.story,
                }), "Business profile updated.")}>
                Save profile
              </GoldButton>
              {can("MANAGE_SETTINGS") && (
                <>
                  <QuietButton disabled={busy}
                    onClick={() => act(() => api.patch(`/businesses/${businessId}/settings`, {
                      show_team: !(business.settings?.show_team ?? true),
                    }), "Team visibility updated.")}>
                    {business.settings?.show_team ? "Hide team publicly" : "Show team publicly"}
                  </QuietButton>
                  <QuietButton disabled={busy}
                    onClick={() => act(() => api.patch(`/businesses/${businessId}/settings`, {
                      allow_contact: !(business.settings?.allow_contact ?? true),
                    }), "Contact preference updated.")}>
                    {business.settings?.allow_contact ? "Stop enquiries" : "Allow enquiries"}
                  </QuietButton>
                </>
              )}
            </div>
            <p className="text-[11px] text-slate-500">{business.disclaimer}</p>
          </div>
        </Panel>
      )}
    </div>
  );
}
