import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AlertTriangle, Ban, Flag, Heart, Lock, ShieldCheck, Sparkles, X } from "lucide-react";
import { toast } from "sonner";
import { api, apiMessage } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { ErrorState, InlineLoader } from "@/components/alexander/States";
import { PersonPhoto } from "@/components/people/PeopleUI";
import { formatDateTime, formatRelative } from "@/lib/format";
import { cn } from "@/lib/utils";

const STATUS_TONE = {
  OPEN: "bg-rose-50 text-rose-700", UNDER_REVIEW: "bg-amber-50 text-amber-800",
  RESOLVED: "bg-emerald-50 text-emerald-700", DISMISSED: "bg-[#f4efe5] text-slate-500",
};
const ACTION_LABELS = {
  WARN: "Send a warning", SUSPEND_USER: "Suspend account", RESTORE_USER: "Restore account",
  HIDE_DATING_PROFILE: "Hide dating profile", REMOVE_EXPERIENCE: "Remove experience", NO_ACTION: "No action needed",
};
const TARGETS = ["CITIZEN", "PROFILE", "DATING_PROFILE", "MESSAGE", "EXPERIENCE", "BUSINESS"];
const select = "rounded-xl border border-[#1a1509]/10 bg-[#ffffff] px-3 py-2 text-sm text-slate-200 outline-none focus:border-gold/60";

const Kpi = ({ label, value, icon: Icon, tone = "text-gold-deep", testId }) => (
  <div data-testid={testId} className="rounded-2xl border border-[#1a1509]/[0.07] bg-[#ffffff] p-4">
    <Icon className={cn("h-5 w-5", tone)} />
    <p className="mt-2 text-2xl font-semibold text-slate-100">{value ?? "—"}</p>
    <p className="text-[12px] text-slate-500">{label}</p>
  </div>
);
const Status = ({ status }) => <span className={cn("rounded-full px-2.5 py-1 text-[11px] font-semibold", STATUS_TONE[status])}>{status?.replace("_", " ")}</span>;

export default function AdminSafety() {
  const { session } = useAuth();
  const isAdmin = session?.account?.role === "ADMIN";
  const [dash, setDash] = useState(null);
  const [list, setList] = useState(null);
  const [filters, setFilters] = useState({ status: "OPEN", reason: "", target_type: "" });
  const [selected, setSelected] = useState(null);
  const [error, setError] = useState("");

  const loadDash = useCallback(async () => {
    try { const { data } = await api.get("/admin/safety/dashboard"); setDash(data); } catch (err) { setError(apiMessage(err)); }
  }, []);
  const loadList = useCallback(async () => {
    try {
      const params = Object.fromEntries(Object.entries(filters).filter(([, v]) => v));
      const { data } = await api.get("/admin/safety/reports", { params });
      setList(data);
    } catch (err) { setError(apiMessage(err)); }
  }, [filters]);

  useEffect(() => { if (isAdmin) loadDash(); }, [isAdmin, loadDash]);
  useEffect(() => { if (isAdmin) loadList(); }, [isAdmin, loadList]);

  if (!isAdmin) {
    return (
      <div data-testid="admin-safety-forbidden" className="mx-auto max-w-lg rounded-3xl border border-[#1a1509]/[0.07] bg-[#ffffff] p-10 text-center">
        <Lock className="mx-auto h-8 w-8 text-gold-deep" />
        <p className="mt-3 font-semibold text-slate-100">Administrators only</p>
        <p className="mt-1 text-sm text-slate-500">The safety dashboard is available to Alexanders.life moderators.</p>
      </div>
    );
  }

  const r = dash?.reports || {};
  const openReport = async (id) => {
    try { const { data } = await api.get(`/admin/safety/reports/${id}`); setSelected(data); } catch (err) { toast.error(apiMessage(err)); }
  };
  const refreshAll = (detail) => { setSelected(detail); loadDash(); loadList(); };

  return (
    <div data-testid="admin-safety-page" className="space-y-8">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="eyebrow">Admin · Trust & Safety</p>
          <h1 className="display mt-2 text-3xl text-slate-100">Safety dashboard</h1>
          <p className="mt-1 text-sm text-slate-500">{dash?.privacy_note || "Private message contents are never shown to administrators."}</p>
        </div>
      </header>
      {error && <ErrorState message={error} onRetry={() => { setError(""); loadDash(); loadList(); }} />}
      {!dash ? <InlineLoader /> : (
        <>
          <section className="grid grid-cols-2 gap-3 md:grid-cols-4 xl:grid-cols-8">
            <Kpi label="Total reports" value={r.total} icon={Flag} testId="kpi-total" />
            <Kpi label="Open" value={r.open} icon={AlertTriangle} tone="text-rose-600" testId="kpi-open" />
            <Kpi label="Under review" value={r.under_review} icon={Sparkles} tone="text-amber-700" testId="kpi-review" />
            <Kpi label="Resolved" value={r.resolved} icon={ShieldCheck} tone="text-emerald-700" testId="kpi-resolved" />
            <Kpi label="Active blocks" value={dash.blocks.active} icon={Ban} testId="kpi-blocks" />
            <Kpi label="Blocks · 7 days" value={dash.blocks.last_7_days} icon={Ban} testId="kpi-blocks-week" />
            <Kpi label="Dating-related" value={r.dating_related} icon={Heart} tone="text-rose-600" testId="kpi-dating" />
            <Kpi label="Experience-related" value={r.experience_related} icon={Sparkles} testId="kpi-experience" />
          </section>

          <div className="grid gap-6 xl:grid-cols-3">
            <section className="rounded-3xl border border-[#1a1509]/[0.07] bg-[#ffffff] p-5" data-testid="safety-categories">
              <h2 className="mb-4 text-[13px] font-bold uppercase tracking-[0.16em] text-gold-deep">Report categories</h2>
              <ul className="space-y-2.5">
                {dash.categories.map((c) => {
                  const max = Math.max(1, ...dash.categories.map((x) => x.count));
                  return (
                    <li key={c.value}>
                      <button type="button" onClick={() => setFilters((f) => ({ ...f, reason: f.reason === c.value ? "" : c.value, status: "" }))} className="w-full text-left">
                        <div className="flex justify-between text-[13px]"><span className={cn("text-slate-300", filters.reason === c.value && "font-semibold text-gold-deep")}>{c.label}</span><span className="text-slate-500">{c.count}</span></div>
                        <div className="mt-1 h-1.5 rounded-full bg-[#f4efe5]"><div className="h-full rounded-full bg-gold" style={{ width: `${(c.count / max) * 100}%` }} /></div>
                      </button>
                    </li>
                  );
                })}
              </ul>
            </section>
            <section className="rounded-3xl border border-[#1a1509]/[0.07] bg-[#ffffff] p-5" data-testid="safety-suspicious">
              <h2 className="mb-4 text-[13px] font-bold uppercase tracking-[0.16em] text-gold-deep">Suspicious activity</h2>
              {dash.suspicious_activity.length ? (
                <ul className="space-y-2.5">{dash.suspicious_activity.map((s, i) => (
                  <li key={`${s.alexander_id}-${i}`} className="rounded-2xl bg-[#faf7f1] px-3 py-2 text-[13px]"><span className="font-semibold text-slate-100">{s.alexander_id}</span><span className="block text-slate-500">{s.signal} · {s.value}</span></li>
                ))}</ul>
              ) : <p className="text-sm text-slate-500">No indicators right now.</p>}
            </section>
            <section className="rounded-3xl border border-[#1a1509]/[0.07] bg-[#ffffff] p-5" data-testid="safety-recent-actions">
              <h2 className="mb-4 text-[13px] font-bold uppercase tracking-[0.16em] text-gold-deep">Recent moderation actions</h2>
              {dash.recent_actions.length ? (
                <ul className="space-y-2.5">{dash.recent_actions.map((a) => (
                  <li key={a.action_id} className="text-[13px]"><span className="font-semibold text-slate-100">{ACTION_LABELS[a.action] || a.action.replace("_", " ").toLowerCase()}</span>{a.target_alexander_id && <span className="text-slate-400"> · {a.target_alexander_id}</span>}<span className="block text-[11px] text-slate-500">{a.admin} · {formatRelative(a.created_at)}</span></li>
                ))}</ul>
              ) : <p className="text-sm text-slate-500">No actions yet.</p>}
            </section>
          </div>
        </>
      )}

      <div className={cn("grid gap-6", selected && "xl:grid-cols-[1fr_minmax(0,520px)]")}>
        <section data-testid="safety-reports">
          <div className="mb-4 flex flex-wrap items-center gap-2">
            <h2 className="mr-auto text-xl font-semibold text-slate-100">Reports</h2>
            <select className={select} value={filters.status} onChange={(e) => setFilters((f) => ({ ...f, status: e.target.value }))} data-testid="safety-filter-status">
              <option value="">All statuses</option>{(list?.statuses || []).map((s) => <option key={s} value={s}>{s.replace("_", " ")}</option>)}
            </select>
            <select className={select} value={filters.reason} onChange={(e) => setFilters((f) => ({ ...f, reason: e.target.value }))} data-testid="safety-filter-reason">
              <option value="">All categories</option>{(list?.categories || []).map((c) => <option key={c.value} value={c.value}>{c.label}</option>)}
            </select>
            <select className={select} value={filters.target_type} onChange={(e) => setFilters((f) => ({ ...f, target_type: e.target.value }))} data-testid="safety-filter-target">
              <option value="">All targets</option>{TARGETS.map((t) => <option key={t} value={t}>{t.replace("_", " ")}</option>)}
            </select>
          </div>
          {!list ? <InlineLoader /> : list.items.length === 0 ? (
            <p className="rounded-3xl bg-[#ffffff] p-8 text-center text-sm text-slate-500">No reports match these filters.</p>
          ) : (
            <ul className="divide-y divide-[#1a1509]/[0.06] overflow-hidden rounded-3xl border border-[#1a1509]/[0.07] bg-[#ffffff]">
              {list.items.map((item) => (
                <li key={item.report_id}>
                  <button type="button" onClick={() => openReport(item.report_id)} data-testid={`safety-report-${item.report_id}`}
                    className={cn("flex w-full flex-wrap items-center gap-3 px-4 py-3.5 text-left hover:bg-[#faf7f1]", selected?.report_id === item.report_id && "bg-gold/[0.08]")}>
                    <Status status={item.status} />
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-sm font-semibold text-slate-100">{item.reason_label} · {item.reported_alexander_id || item.target_type}</span>
                      <span className="block truncate text-[12px] text-slate-500">{item.target_type.replace("_", " ")} · by {item.reporter_alexander_id} · {formatRelative(item.created_at)}{item.notes_count ? ` · ${item.notes_count} notes` : ""}</span>
                    </span>
                    {item.dating_related && <Heart className="h-4 w-4 text-rose-500" aria-label="Dating-related" />}
                  </button>
                </li>
              ))}
            </ul>
          )}
        </section>
        {selected && <ReportPanel report={selected} onClose={() => setSelected(null)} onUpdated={refreshAll} />}
      </div>
    </div>
  );
}

const ReportPanel = ({ report, onClose, onUpdated }) => {
  const [note, setNote] = useState("");
  const [status, setStatus] = useState(report.status);
  const [statusNote, setStatusNote] = useState("");
  const [actionNote, setActionNote] = useState("");
  const [resolve, setResolve] = useState(true);
  const [busy, setBusy] = useState("");
  useEffect(() => { setStatus(report.status); }, [report]);
  const u = report.reported_user;
  const t = report.target || {};

  const run = async (key, fn, msg) => {
    setBusy(key);
    try { const { data } = await fn(); toast.success(msg); onUpdated(data); return true; }
    catch (err) { toast.error(apiMessage(err)); return false; }
    finally { setBusy(""); }
  };

  return (
    <aside data-testid="safety-report-panel" className="space-y-5 self-start rounded-3xl border border-gold/30 bg-[#ffffff] p-5 sm:p-6 xl:sticky xl:top-24">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="eyebrow">Report · {report.target_type.replace("_", " ")}</p>
          <h2 className="mt-1 text-xl font-semibold text-slate-100">{report.reason_label}</h2>
          <p className="text-[12px] text-slate-500">Filed {formatDateTime(report.created_at)} by {report.reporter?.alexander_id} ({report.reporter?.reports_filed} reports filed)</p>
        </div>
        <button type="button" onClick={onClose} aria-label="Close" className="grid h-8 w-8 place-items-center rounded-full border border-[#1a1509]/10 text-slate-500"><X className="h-4 w-4" /></button>
      </div>
      <div className="flex flex-wrap gap-2"><Status status={report.status} />{report.dating_related && <span className="rounded-full bg-rose-50 px-2.5 py-1 text-[11px] font-semibold text-rose-700">Dating-related</span>}</div>
      {report.description && <p className="rounded-2xl bg-[#faf7f1] px-4 py-3 text-sm text-slate-200">“{report.description}”</p>}

      {u && (
        <section className="rounded-2xl border border-[#1a1509]/[0.07] p-4" data-testid="safety-reported-user">
          <div className="flex items-center gap-3">
            <div className="h-14 w-14 overflow-hidden rounded-2xl"><PersonPhoto src={u.avatar_url} alt={u.alexander_id} /></div>
            <div className="min-w-0 flex-1">
              <Link to={`/person/${u.alexander_id}`} className="font-semibold text-slate-100 hover:text-gold-deep">{u.alexander_id}</Link>
              <p className="text-[12px] text-slate-500">Account {u.account_status?.toLowerCase()} · joined {formatRelative(u.joined_at)}</p>
            </div>
          </div>
          <dl className="mt-3 grid grid-cols-2 gap-x-4 gap-y-1.5 text-[12px]">
            <dt className="text-slate-500">Age confirmed</dt><dd className="text-slate-200">{u.age_confirmed ? `Yes (${u.age})` : "No DOB"}</dd>
            <dt className="text-slate-500">Dating profile</dt><dd className="text-slate-200">{u.dating_enabled ? `On · ${u.dating_visibility}` : "Off"}</dd>
            <dt className="text-slate-500">Reports against</dt><dd className="text-slate-200">{u.reports_against} ({u.open_reports_against} open)</dd>
            <dt className="text-slate-500">Blocked by</dt><dd className="text-slate-200">{u.blocked_by_count} people</dd>
            <dt className="text-slate-500">Photos</dt><dd className="text-slate-200">{u.photos}</dd>
            <dt className="text-slate-500">Location</dt><dd className="text-slate-200">{u.location || "—"}</dd>
          </dl>
          {(u.headline || u.intro) && <p className="mt-3 text-[13px] text-slate-400">{u.headline}{u.intro ? ` — ${u.intro}` : ""}</p>}
        </section>
      )}

      {t.type === "EXPERIENCE" && (
        <section className="rounded-2xl border border-[#1a1509]/[0.07] p-4 text-[13px]">
          <p className="font-semibold text-slate-100">Experience: {t.title}</p>
          <p className="text-slate-500">{t.category} · {t.status} · {t.visibility} · {t.city_name || "Anywhere"} · {t.participant_count} people</p>
          {t.description && <p className="mt-2 text-slate-300">{t.description}</p>}
        </section>
      )}
      {t.type === "MESSAGE" && (
        <section className="rounded-2xl border border-[#1a1509]/[0.07] p-4 text-[13px] text-slate-400">
          <Lock className="mr-1 inline h-4 w-4" /> Message from {t.sender} · {formatDateTime(t.sent_at)} · {t.status}. Content is private and not shown.
        </section>
      )}

      <section className="space-y-2">
        <h3 className="text-[12px] font-bold uppercase tracking-[0.16em] text-gold-deep">Status</h3>
        <div className="flex flex-wrap gap-2">
          <select className={select} value={status} onChange={(e) => setStatus(e.target.value)} data-testid="safety-status-select">
            {report.statuses.map((s) => <option key={s} value={s}>{s.replace("_", " ")}</option>)}
          </select>
          <input className={cn(select, "min-w-0 flex-1")} placeholder="Resolution note (shared in the audit trail)" value={statusNote} onChange={(e) => setStatusNote(e.target.value)} maxLength={500} />
          <button type="button" disabled={busy === "status"} data-testid="safety-status-save"
            onClick={() => run("status", () => api.patch(`/admin/safety/reports/${report.report_id}/status`, { status, resolution_note: statusNote || null }), "Status updated.")}
            className="rounded-full bg-[#1a1509] px-4 py-2 text-sm font-semibold text-[#faf7f1]">Update</button>
        </div>
      </section>

      <section className="space-y-2">
        <h3 className="text-[12px] font-bold uppercase tracking-[0.16em] text-gold-deep">Moderation action</h3>
        <input className={cn(select, "w-full")} placeholder="Why? (internal)" value={actionNote} onChange={(e) => setActionNote(e.target.value)} maxLength={500} data-testid="safety-action-note" />
        <label className="flex items-center gap-2 text-[13px] text-slate-400"><input type="checkbox" checked={resolve} onChange={(e) => setResolve(e.target.checked)} className="accent-[#c8a24a]" /> Resolve the report after this action</label>
        <div className="flex flex-wrap gap-2">
          {report.available_actions.filter((a) => a !== "REMOVE_EXPERIENCE" || t.type === "EXPERIENCE").map((a) => (
            <button key={a} type="button" disabled={!!busy} data-testid={`safety-action-${a.toLowerCase()}`}
              onClick={() => run(a, () => api.post(`/admin/safety/reports/${report.report_id}/actions`, { action: a, note: actionNote || null, resolve }), `${ACTION_LABELS[a]} — done.`)}
              className={cn("rounded-full border px-3.5 py-2 text-[12px] font-semibold",
                a === "SUSPEND_USER" || a === "REMOVE_EXPERIENCE" ? "border-rose-200 text-rose-700 hover:bg-rose-50" : "border-[#1a1509]/10 text-slate-300 hover:border-gold/50")}>
              {ACTION_LABELS[a]}
            </button>
          ))}
        </div>
      </section>

      <section className="space-y-2">
        <h3 className="text-[12px] font-bold uppercase tracking-[0.16em] text-gold-deep">Internal notes</h3>
        {report.internal_notes.length === 0 && <p className="text-[13px] text-slate-500">No notes yet. Notes are visible to moderators only.</p>}
        <ul className="space-y-2">{report.internal_notes.map((n) => (
          <li key={n.note_id} className="rounded-2xl bg-[#faf7f1] px-3 py-2 text-[13px] text-slate-200">{n.note}<span className="block text-[11px] text-slate-500">{n.admin} · {formatRelative(n.created_at)}</span></li>
        ))}</ul>
        <div className="flex gap-2">
          <input className={cn(select, "min-w-0 flex-1")} placeholder="Add an internal note" value={note} onChange={(e) => setNote(e.target.value)} maxLength={1000} data-testid="safety-note-input" />
          <button type="button" disabled={!note.trim() || busy === "note"} data-testid="safety-note-save"
            onClick={async () => { if (await run("note", () => api.post(`/admin/safety/reports/${report.report_id}/notes`, { note }), "Note added.")) setNote(""); }}
            className="rounded-full bg-gold px-4 py-2 text-sm font-semibold text-obsidian disabled:opacity-50">Add</button>
        </div>
      </section>

      {report.actions.length > 0 && (
        <section>
          <h3 className="mb-2 text-[12px] font-bold uppercase tracking-[0.16em] text-gold-deep">History</h3>
          <ul className="space-y-1.5 text-[12px] text-slate-400">{report.actions.map((a) => (
            <li key={a.action_id}>{formatDateTime(a.created_at)} · <span className="font-semibold text-slate-200">{ACTION_LABELS[a.action] || a.action.replace("_", " ").toLowerCase()}</span> · {a.admin}{a.note ? ` — ${a.note}` : ""}</li>
          ))}</ul>
        </section>
      )}
    </aside>
  );
};
