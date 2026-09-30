import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { CalendarDays, MapPin, Users } from "lucide-react";
import { toast } from "sonner";
import { api, apiMessage } from "@/lib/api";
import { EXPERIENCE_EMOJI } from "@/constants/people";
import { formatDateTime } from "@/lib/format";
import {
  Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle,
} from "@/components/ui/dialog";
import { cn } from "@/lib/utils";

const field = "w-full rounded-xl border border-[#1a1509]/10 bg-[#ffffff] px-3.5 py-2.5 text-sm text-slate-100 outline-none focus:border-gold/60";

export const ExperienceCard = ({ experience: e, testId }) => (
  <Link to={`/experiences/${e.experience_id}`} data-testid={testId || `experience-card-${e.experience_id}`}
    className="group flex flex-col gap-3 rounded-3xl border border-[#1a1509]/[0.07] bg-[#ffffff] p-5 shadow-[0_20px_40px_-34px_rgba(26,21,9,0.5)] transition-all hover:-translate-y-0.5 hover:border-gold/40">
    <div className="flex items-start justify-between gap-3">
      <span className="grid h-12 w-12 place-items-center rounded-2xl bg-[#faf7f1] text-2xl">{EXPERIENCE_EMOJI[e.category] || "✨"}</span>
      <span className={cn("rounded-full px-2.5 py-1 text-[11px] font-semibold",
        e.status === "FULL" ? "bg-[#f4efe5] text-slate-500" : "bg-emerald-50 text-emerald-700")}>
        {e.status === "FULL" ? "Full" : e.looking_for_company ? "Looking for company" : "Open"}
      </span>
    </div>
    <div>
      <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-gold-deep">{e.category_label}</p>
      <h3 className="mt-1 text-base font-semibold leading-snug text-slate-100 group-hover:text-gold-deep">{e.title}</h3>
    </div>
    <div className="mt-auto space-y-1.5 text-[12px] text-slate-400">
      {(e.place_name || e.city_name) && (
        <p className="flex items-center gap-1.5"><MapPin className="h-3.5 w-3.5" />{[e.place_name, e.city_name].filter(Boolean).join(" · ")}</p>
      )}
      {e.starts_at && <p className="flex items-center gap-1.5"><CalendarDays className="h-3.5 w-3.5" />{formatDateTime(e.starts_at)}</p>}
      <p className="flex items-center gap-1.5"><Users className="h-3.5 w-3.5" />{e.participant_count} going · {e.spots_left} spot{e.spots_left === 1 ? "" : "s"} left</p>
    </div>
    {e.host && <p className="border-t border-[#1a1509]/[0.06] pt-3 text-[12px] text-slate-500">Hosted by <span className="font-medium text-slate-200">{e.host.alexander_id}</span></p>}
  </Link>
);

/** Create an experience — optionally inviting someone straight away. */
export const CreateExperienceDialog = ({ open, onOpenChange, inviteAlexanderId, onCreated, defaultCategory = "COFFEE" }) => {
  const [categories, setCategories] = useState([]);
  const [cities, setCities] = useState([]);
  const [form, setForm] = useState({ title: "", category: defaultCategory, description: "", city_id: "", starts_at: "",
    capacity: 2, visibility: inviteAlexanderId ? "INVITE_ONLY" : "PUBLIC", looking_for_company: !inviteAlexanderId, invite_message: "" });
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!open) return;
    Promise.all([api.get("/experiences/categories"), api.get("/discover/world")])
      .then(([c, w]) => { setCategories(c.data.categories); setCities(w.data.cities); })
      .catch(() => {});
  }, [open]);

  const set = (k) => (ev) => setForm((f) => ({ ...f, [k]: ev.target.type === "checkbox" ? ev.target.checked : ev.target.value }));

  const submit = async (ev) => {
    ev.preventDefault();
    setBusy(true);
    try {
      const payload = { ...form, capacity: Number(form.capacity) || 2,
        city_id: form.city_id || null,
        starts_at: form.starts_at ? new Date(form.starts_at).toISOString() : null,
        invite_alexander_id: inviteAlexanderId || null };
      const { data } = await api.post("/experiences", payload);
      if (data.invite_error) toast.error(`Experience created, but the invitation wasn't sent: ${data.invite_error}`);
      else toast.success(inviteAlexanderId ? `Experience created and ${inviteAlexanderId} invited.` : "Your experience is live.");
      onOpenChange(false);
      onCreated?.(data);
    } catch (err) {
      toast.error(apiMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[92vh] overflow-y-auto border-[#1a1509]/10 bg-[#ffffff] sm:max-w-lg" data-testid="create-experience-dialog">
        <DialogHeader>
          <DialogTitle className="text-slate-100">{inviteAlexanderId ? `Do something with ${inviteAlexanderId}` : "Create an experience"}</DialogTitle>
          <DialogDescription className="text-slate-500">Don’t just match — give people something to do together in the Alexander world.</DialogDescription>
        </DialogHeader>
        <form onSubmit={submit} className="space-y-4">
          <div className="grid grid-cols-5 gap-2">
            {categories.map((c) => (
              <button type="button" key={c.value} onClick={() => setForm((f) => ({ ...f, category: c.value }))}
                data-testid={`experience-category-${c.value.toLowerCase()}`}
                className={cn("flex flex-col items-center gap-1 rounded-2xl border p-2 text-[10px] font-medium",
                  form.category === c.value ? "border-gold bg-gold/[0.12] text-gold-deep" : "border-[#1a1509]/10 text-slate-400")}>
                <span className="text-lg">{EXPERIENCE_EMOJI[c.value]}</span>{c.label}
              </button>
            ))}
          </div>
          <input className={field} placeholder="e.g. Sunset coffee at the Sky Deck" value={form.title} onChange={set("title")}
            required minLength={3} maxLength={90} data-testid="experience-title-input" />
          <textarea className={cn(field, "min-h-[80px]")} placeholder="What will you do together?" value={form.description}
            onChange={set("description")} maxLength={800} data-testid="experience-description-input" />
          <div className="grid gap-3 sm:grid-cols-2">
            <select className={field} value={form.city_id} onChange={set("city_id")} data-testid="experience-city-select">
              <option value="">Anywhere in Alexander</option>
              {cities.map((c) => <option key={c.city_id} value={c.city_id}>{c.name}{c.country ? `, ${c.country}` : ""}</option>)}
            </select>
            <input type="datetime-local" className={field} value={form.starts_at} onChange={set("starts_at")} data-testid="experience-start-input" />
            <input type="number" min={2} max={50} className={field} value={form.capacity} onChange={set("capacity")} data-testid="experience-capacity-input" aria-label="Capacity" />
            <select className={field} value={form.visibility} onChange={set("visibility")} data-testid="experience-visibility-select">
              <option value="PUBLIC">Anyone can find it</option>
              <option value="CONNECTIONS">Connections only</option>
              <option value="INVITE_ONLY">Invite only</option>
            </select>
          </div>
          <label className="flex items-center gap-2 text-sm text-slate-300">
            <input type="checkbox" checked={form.looking_for_company} onChange={set("looking_for_company")} className="accent-[#c8a24a]" />
            I’m looking for company — show this in “People looking for company”
          </label>
          {inviteAlexanderId && (
            <input className={field} placeholder="Add a short note (optional)" value={form.invite_message} onChange={set("invite_message")} maxLength={280} data-testid="experience-invite-message" />
          )}
          <button type="submit" disabled={busy} data-testid="experience-submit"
            className="w-full rounded-full bg-gold py-3 text-sm font-semibold text-obsidian transition hover:bg-gold-muted disabled:opacity-60">
            {busy ? "Creating…" : inviteAlexanderId ? "Create & send invitation" : "Create experience"}
          </button>
        </form>
      </DialogContent>
    </Dialog>
  );
};

/** Invite someone to one of my upcoming experiences — or create a new one. */
export const InviteToExperienceDialog = ({ open, onOpenChange, alexanderId }) => {
  const [mine, setMine] = useState([]);
  const [creating, setCreating] = useState(false);
  useEffect(() => {
    if (open) api.get("/experiences/mine").then(({ data }) => setMine(data.upcoming)).catch(() => {});
  }, [open]);

  const invite = async (experienceId) => {
    try {
      await api.post(`/experiences/${experienceId}/invite`, { alexander_id: alexanderId });
      toast.success(`Invitation sent to ${alexanderId}.`);
      onOpenChange(false);
    } catch (err) {
      toast.error(apiMessage(err));
    }
  };

  if (creating) {
    return <CreateExperienceDialog open={open} onOpenChange={(v) => { setCreating(false); onOpenChange(v); }} inviteAlexanderId={alexanderId} />;
  }
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="border-[#1a1509]/10 bg-[#ffffff] sm:max-w-md" data-testid="invite-experience-dialog">
        <DialogHeader>
          <DialogTitle className="text-slate-100">Invite {alexanderId} to an experience</DialogTitle>
          <DialogDescription className="text-slate-500">Coffee, dinner, a city walk — make the next step easy.</DialogDescription>
        </DialogHeader>
        <button type="button" onClick={() => setCreating(true)} data-testid="invite-create-new"
          className="w-full rounded-2xl border border-dashed border-gold/50 px-4 py-4 text-left text-sm font-semibold text-gold-deep hover:bg-gold/[0.06]">
          + Plan something new together
        </button>
        {mine.length > 0 && <p className="eyebrow mt-2">Your upcoming experiences</p>}
        <ul className="max-h-72 space-y-2 overflow-y-auto">
          {mine.map((e) => (
            <li key={e.experience_id}>
              <button type="button" onClick={() => invite(e.experience_id)} data-testid={`invite-to-${e.experience_id}`}
                className="flex w-full items-center gap-3 rounded-2xl border border-[#1a1509]/10 px-4 py-3 text-left hover:border-gold/40">
                <span className="text-xl">{EXPERIENCE_EMOJI[e.category]}</span>
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-sm font-medium text-slate-100">{e.title}</span>
                  <span className="block text-[12px] text-slate-500">{e.city_name || "Anywhere"}{e.starts_at ? ` · ${formatDateTime(e.starts_at)}` : ""}</span>
                </span>
              </button>
            </li>
          ))}
        </ul>
      </DialogContent>
    </Dialog>
  );
};
