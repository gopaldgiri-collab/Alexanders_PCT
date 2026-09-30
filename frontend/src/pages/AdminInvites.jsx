import { useEffect, useState } from "react";
import { BarChart3 } from "lucide-react";
import { api, apiMessage } from "@/lib/api";
import { ErrorState, InlineLoader } from "@/components/alexander/States";
import { cn } from "@/lib/utils";

const STEPS = [
  ["shared", "Invite shared", "bg-gold"],
  ["opened", "Invite opened", "bg-discover"],
  ["signup_started", "Signup started", "bg-connect"],
  ["signup_completed", "Signup completed", "bg-connect-deep"],
  ["onboarded", "Onboarding completed", "bg-date"],
  ["first_discovery", "First discovery", "bg-date-deep"],
];
const RANGES = [7, 30, 90];

/** Admin-only, aggregate invite funnel. Numbers only — no names, emails or profiles. */
export default function AdminInvites() {
  const [days, setDays] = useState(30);
  const [step, setStep] = useState("opened");
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    setData(null); setError("");
    api.get("/invites/admin/insights", { params: { days } }).then(({ data: d }) => setData(d))
      .catch((err) => setError(err?.response?.status === 403 ? "Invite insights are only available to admins." : apiMessage(err)));
  }, [days]);

  const max = data ? Math.max(1, ...data.series.map((s) => s[step])) : 1;
  const label = (d) => {
    const dt = new Date(`${d}T00:00:00Z`);
    return days <= 7 ? dt.toLocaleDateString(undefined, { weekday: "short", day: "numeric" }) : dt.toLocaleDateString(undefined, { day: "numeric", month: "short" });
  };

  return (
    <div data-testid="admin-invites-page" className="mx-auto max-w-5xl space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="eyebrow flex items-center gap-2"><BarChart3 className="h-4 w-4" /> Admin</p>
          <h1 className="display mt-1 text-3xl text-slate-100">Invite insights</h1>
          <p className="mt-1 text-sm text-slate-500">Aggregate growth funnel from personal invite links.</p>
        </div>
        <div className="flex gap-2" data-testid="admin-invites-range">
          {RANGES.map((r) => (
            <button key={r} type="button" onClick={() => setDays(r)} data-testid={`admin-invites-range-${r}`}
              className={cn("min-h-[40px] rounded-full px-4 text-sm font-semibold", days === r ? "bg-[#1a1509] text-[#ffffff]" : "bg-[#ffffff] text-slate-300")}>{r} days</button>
          ))}
        </div>
      </header>
      {error && <ErrorState message={error} />}
      {!data && !error && <InlineLoader />}
      {data && (
        <>
          <section className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6" data-testid="admin-invites-funnel">
            {STEPS.map(([k, name, color], i) => {
              const prev = i > 0 ? data.totals[STEPS[i - 1][0]] : null;
              return (
                <button key={k} type="button" onClick={() => setStep(k)} data-testid={`admin-invites-total-${k}`}
                  className={cn("rounded-3xl border bg-[#ffffff] p-4 text-left", step === k ? "border-gold" : "border-transparent")}>
                  <span className={cn("block h-1 w-8 rounded-full", color)} />
                  <p className="display mt-3 text-3xl text-slate-100">{data.totals[k]}</p>
                  <p className="mt-1 text-[12px] text-slate-500">{name}</p>
                  {prev ? <p className="mt-1 text-[11px] text-slate-500">{Math.round((data.totals[k] / prev) * 100)}% of previous</p> : null}
                </button>
              );
            })}
          </section>
          <section className="rounded-3xl bg-[#ffffff] p-5" data-testid="admin-invites-chart">
            <p className="text-sm font-semibold text-slate-100">{STEPS.find((s) => s[0] === step)[1]} per day</p>
            <div className="mt-4 flex h-48 items-end gap-[2px] overflow-x-auto">
              {data.series.map((s) => (
                <div key={s.day} className="flex min-w-[10px] flex-1 flex-col items-center justify-end" title={`${s.day}: ${s[step]}`}>
                  <span className="mb-1 text-[10px] text-slate-500">{days <= 30 && s[step] ? s[step] : ""}</span>
                  <div className={cn("w-full rounded-t", STEPS.find((x) => x[0] === step)[2])} style={{ height: `${(s[step] / max) * 100}%`, minHeight: s[step] ? 4 : 1 }} />
                </div>
              ))}
            </div>
            {days <= 7 && (
              <div className="mt-2 flex gap-[2px]">{data.series.map((s) => <span key={s.day} className="flex-1 text-center text-[11px] text-slate-500">{label(s.day)}</span>)}</div>
            )}
            {days > 7 && <p className="mt-2 flex justify-between text-[11px] text-slate-500"><span>{label(data.series[0].day)}</span><span>{label(data.series[data.series.length - 1].day)}</span></p>}
          </section>
          <p className="text-[12px] text-slate-500">{data.invites_generated} invite links generated · {data.note}</p>
        </>
      )}
    </div>
  );
}
