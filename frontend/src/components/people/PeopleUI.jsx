import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Check, Heart, MapPin, MessageCircle, ShieldCheck, Sparkles, UserPlus, X } from "lucide-react";
import { toast } from "sonner";
import { api, apiMessage, resolveMedia } from "@/lib/api";
import { MODES, lookingForEmoji } from "@/constants/people";
import { cn } from "@/lib/utils";

/* ------------------------------------------------------------------ */
/* Small building blocks                                               */
/* ------------------------------------------------------------------ */

export const Chip = ({ children, active = false, className, ...props }) => (
  <span {...props}
    className={cn("inline-flex items-center gap-1 rounded-full border px-2.5 py-1 text-[12px] leading-none",
      active ? "border-gold/50 bg-gold/[0.14] text-gold-deep" : "border-[#1a1509]/10 bg-[#faf7f1] text-slate-300",
      className)}>
    {children}
  </span>
);

/** Toggleable chip group used by onboarding, profile editing and filters. */
export const ChipPicker = ({ options, value = [], onChange, max, testId, single = false }) => {
  const toggle = (opt) => {
    const v = typeof opt === "string" ? opt : opt.value;
    if (single) return onChange(value.includes(v) ? [] : [v]);
    if (value.includes(v)) return onChange(value.filter((x) => x !== v));
    if (max && value.length >= max) return toast.message(`You can choose up to ${max}.`);
    return onChange([...value, v]);
  };
  return (
    <div className="flex flex-wrap gap-2" data-testid={testId}>
      {options.map((opt) => {
        const v = typeof opt === "string" ? opt : opt.value;
        const label = typeof opt === "string" ? opt : `${opt.emoji ? `${opt.emoji} ` : ""}${opt.label}`;
        const on = value.includes(v);
        return (
          <button type="button" key={v} onClick={() => toggle(opt)} aria-pressed={on}
            data-testid={`${testId}-${String(v).toLowerCase().replace(/[^a-z0-9]+/g, "-")}`}
            className={cn("rounded-full border px-3.5 py-2 text-[13px] transition-all duration-200",
              on ? "border-gold bg-gold/[0.16] font-medium text-gold-deep shadow-[0_6px_16px_-10px_rgba(143,107,22,0.7)]"
                : "border-[#1a1509]/10 bg-[#ffffff] text-slate-300 hover:border-gold/40")}>
            {on && <Check className="-ml-0.5 mr-1 inline h-3.5 w-3.5" />}{label}
          </button>
        );
      })}
    </div>
  );
};

export const PersonPhoto = ({ src, alt, className, rounded = "rounded-2xl" }) => {
  const url = resolveMedia(src);
  return url ? (
    <img src={url} alt={alt} loading="lazy" className={cn("h-full w-full object-cover", rounded, className)} />
  ) : (
    <div className={cn("grid h-full w-full place-items-center bg-gradient-to-br from-[#f3e7c7] to-[#faf7f1] text-3xl font-semibold text-gold-deep", rounded, className)}>
      {(alt || "A").replace("Alexander_", "").charAt(0)}
    </div>
  );
};

export const DemoTag = ({ testId, className }) => (
  <span data-testid={testId} className={cn("rounded-full bg-[#ffffff]/95 px-2.5 py-1 text-[11px] font-semibold text-slate-400", className)}>
    Demo member
  </span>
);

export const CompatibilityPill = ({ compatibility, className }) => {
  if (!compatibility?.label) return null;
  return (
    <span data-testid="compatibility-pill"
      title="Based on shared interests, intentions, broad location, lifestyle and mutual connections — never guesswork."
      className={cn("inline-flex items-center gap-1 rounded-full bg-[#ffffff]/95 px-2.5 py-1 text-[11px] font-semibold text-gold-deep shadow-sm", className)}>
      <Sparkles className="h-3 w-3" /> {compatibility.label}
    </span>
  );
};

/* ------------------------------------------------------------------ */
/* Actions                                                             */
/* ------------------------------------------------------------------ */

export function usePersonActions(person, onChanged) {
  const navigate = useNavigate();
  const [busy, setBusy] = useState("");
  const id = person?.alexander_id;
  const rel = person?.relationship || {};
  const dating = person?.dating_state || {};

  const run = async (key, fn, success) => {
    setBusy(key);
    try {
      const { data } = await fn();
      if (success) toast.success(typeof success === "function" ? success(data) : success);
      onChanged?.(key, data);
      return data;
    } catch (err) {
      toast.error(apiMessage(err));
      return null;
    } finally {
      setBusy("");
    }
  };

  return {
    busy,
    connect: () => {
      if (rel.connection_status === "PENDING_INCOMING")
        return run("connect", () => api.post(`/social/connections/${rel.connection_id}/accept`), "You're now connected. Say hello!");
      return run("connect", () => api.post("/social/connections", { alexander_id: id }), "Connection request sent.");
    },
    interest: () => dating.interested
      ? run("interest", () => api.delete(`/matches/${id}`), "Interest withdrawn.")
      : run("interest", () => api.post("/matches", { alexander_id: id }),
        (d) => (d.matched ? `It's a match with ${id}! Start a conversation.` : "We'll let you know if it's mutual.")),
    pass: () => run("pass", () => api.post("/discover/pass", { alexander_id: id }), "Got it — we'll show you other people."),
    message: () => navigate(`/messages?citizen=${id}`),
  };
}

export const ConnectButton = ({ person, actions, className }) => {
  const rel = person?.relationship || {};
  if (!rel || rel.is_self) return null;
  const base = "inline-flex flex-1 items-center justify-center gap-1.5 rounded-full px-4 py-2.5 text-[13px] font-semibold transition-all";
  if (rel.connection_status === "ACCEPTED" || rel.can_message) {
    return (
      <button type="button" onClick={actions.message} data-testid={`person-message-${person.alexander_id}`}
        className={cn(base, "bg-[#1a1509] text-[#faf7f1] hover:bg-[#2a2314]", className)}>
        <MessageCircle className="h-4 w-4" /> Message
      </button>
    );
  }
  if (rel.connection_status === "PENDING_OUTGOING") {
    return <span className={cn(base, "border border-[#1a1509]/10 text-slate-500", className)}>Requested</span>;
  }
  if (rel.connection_status === "PENDING_INCOMING" || rel.can_connect) {
    return (
      <button type="button" onClick={actions.connect} disabled={actions.busy === "connect"}
        data-testid={`person-connect-${person.alexander_id}`}
        className={cn(base, "bg-gold text-obsidian hover:bg-gold-muted disabled:opacity-60", className)}>
        <UserPlus className="h-4 w-4" /> {rel.connection_status === "PENDING_INCOMING" ? "Accept" : "Connect"}
      </button>
    );
  }
  return null;
};

export const InterestButton = ({ person, actions, compact = false }) => {
  if (!person?.dating) return null;
  const on = person?.dating_state?.interested;
  const matched = person?.dating_state?.matched;
  return (
    <button type="button" onClick={actions.interest} disabled={actions.busy === "interest"}
      aria-pressed={on} data-testid={`person-interest-${person.alexander_id}`}
      title={matched ? "It's a match" : on ? "You're interested" : "I'm interested"}
      className={cn("inline-flex items-center justify-center gap-1.5 rounded-full border text-[13px] font-semibold transition-all",
        compact ? "h-10 w-10" : "px-4 py-2.5",
        on ? "border-date/60 bg-date-pale text-date-deep" : "border-[#1a1509]/10 bg-[#ffffff] text-slate-300 hover:border-date/60 hover:text-date-deep")}>
      <Heart className={cn("h-4 w-4", on && "fill-current")} />
      {!compact && (matched ? "Matched" : on ? "Interested" : "Interested?")}
    </button>
  );
};

/* ------------------------------------------------------------------ */
/* Person card — people are the visual focus                           */
/* ------------------------------------------------------------------ */

export const PersonCard = ({ person, onChanged, onRemove, mode = "ALL", testId }) => {
  const [local, setLocal] = useState(person);
  const actions = usePersonActions(local, (key, data) => {
    if (key === "pass") return onRemove?.(local.alexander_id);
    if (key === "interest") setLocal((p) => ({ ...p, dating_state: { interested: data.interested, matched: data.matched } }));
    if (key === "connect") setLocal((p) => ({ ...p, relationship: data?.is_self === false ? data : { ...p.relationship, connection_status: "PENDING_OUTGOING", can_connect: false } }));
    onChanged?.();
  });
  if (!local) return null;
  const c = local.compatibility || {};
  const profileLink = `/person/${local.alexander_id}`;

  return (
    <article data-testid={testId || `person-card-${local.alexander_id}`}
      className="group flex flex-col overflow-hidden rounded-3xl border border-[#1a1509]/[0.07] bg-[#ffffff] shadow-[0_24px_48px_-36px_rgba(26,21,9,0.45)] transition-all duration-300 hover:-translate-y-0.5 hover:shadow-[0_30px_60px_-34px_rgba(111,82,16,0.45)]">
      <Link to={profileLink} className="relative block aspect-[4/5] overflow-hidden">
        <PersonPhoto src={local.avatar_url} alt={local.alexander_id} rounded="rounded-none"
          className="transition-transform duration-700 group-hover:scale-[1.03]" />
        <div className="absolute inset-0 bg-gradient-to-t from-[rgba(20,14,4,0.78)] via-[rgba(20,14,4,0.1)] to-transparent" />
        <div className="absolute left-3 top-3 flex flex-wrap gap-1.5">
          {local.is_demo && <DemoTag testId={`person-demo-tag-${local.alexander_id}`} />}
          <CompatibilityPill compatibility={c} />
          {local.dating_state?.matched && (
            <span className="rounded-full bg-date-deep px-2.5 py-1 text-[11px] font-semibold text-[#ffffff]">It’s a match</span>
          )}
        </div>
        {local.presence === "ONLINE" && (
          <span className="absolute right-3 top-3 h-3 w-3 rounded-full border-2 border-[#ffffff] bg-emerald-500" title="Online" />
        )}
        <div className="absolute inset-x-0 bottom-0 p-4 text-[#ffffff]">
          <p className="flex items-center gap-1.5 text-lg font-semibold tracking-tight">
            {local.alexander_id}{local.age ? <span className="font-normal opacity-90">, {local.age}</span> : null}
            {local.verified?.length > 0 && <ShieldCheck className="h-4 w-4 text-[#e7d6a8]" aria-label="Verified" />}
          </p>
          {local.location && (
            <p className="mt-0.5 flex items-center gap-1 text-[13px] opacity-90"><MapPin className="h-3.5 w-3.5" />{local.location}{local.distance_band ? <span className="opacity-80"> · {local.distance_band}</span> : null}</p>
          )}
        </div>
      </Link>

      <div className="flex flex-1 flex-col gap-3 p-4">
        {local.private || local.limited ? (
          <p className="text-sm text-slate-500">{local.headline || "This person shares more once you're connected."}</p>
        ) : (
          <>
            {(local.headline || local.intro) && (
              <p className="line-clamp-2 text-[13px] leading-relaxed text-slate-300">{local.headline || local.intro}</p>
            )}
            {local.interests?.length > 0 && (
              <p className="text-[12px] font-medium text-slate-400">{local.interests.slice(0, 4).join(" • ")}</p>
            )}
            {local.prompt?.answer && (
              <p className="line-clamp-2 border-l-2 border-gold/50 pl-3 text-[12px] italic text-slate-300" data-testid={`person-prompt-${local.alexander_id}`}>
                <span className="not-italic text-gold-deep">{local.prompt.prompt}</span> {local.prompt.answer}
              </p>
            )}
            {(local.dating?.intent_label || local.looking_for_labels?.length > 0) && (
              <div>
                <p className="eyebrow mb-1.5 !text-[9px]">Looking for</p>
                <div className="flex flex-wrap gap-1.5">
                  {local.dating?.intent_label && mode !== "CONNECT" ? (
                    <Chip active>❤️ {local.dating.intent_label}</Chip>
                  ) : (
                    local.looking_for.slice(0, 2).map((v, i) => (
                      <Chip key={v}>{lookingForEmoji(v)} {local.looking_for_labels[i]}</Chip>
                    ))
                  )}
                </div>
              </div>
            )}
            {(c.common_interests?.length > 0 || c.reasons?.length > 0) && (
              <div className="rounded-2xl bg-[#faf7f1] px-3 py-2.5">
                <p className="text-[11px] font-semibold text-gold-deep">
                  {c.in_common?.length > 1 ? `${c.in_common.length} things in common` : c.common_interests?.length > 0 ? "You both like" : "Why you might click"}
                </p>
                <p className="mt-0.5 text-[12px] text-slate-300">
                  {c.in_common?.length > 1 ? c.in_common.slice(0, 3).map((x) => x.label).join(" • ") : c.common_interests?.length > 0 ? c.common_interests.slice(0, 3).join(" • ") : c.reasons.slice(0, 2).join(" · ")}
                </p>
              </div>
            )}
          </>
        )}

        <div className="mt-auto flex items-center gap-2 pt-1">
          <Link to={profileLink} data-testid={`person-view-${local.alexander_id}`}
            className="inline-flex flex-1 items-center justify-center rounded-full border border-[#1a1509]/10 px-4 py-2.5 text-[13px] font-semibold text-slate-200 transition-colors hover:border-gold/50">
            View profile
          </Link>
          <ConnectButton person={local} actions={actions} />
          {(mode === "DATE" || local.dating) && !local.is_demo && <InterestButton person={local} actions={actions} compact />}
          {onRemove && (
            <button type="button" onClick={actions.pass} title="Not now" aria-label="Not now"
              data-testid={`person-pass-${local.alexander_id}`}
              className="grid h-10 w-10 shrink-0 place-items-center rounded-full border border-[#1a1509]/10 text-slate-500 hover:text-slate-200">
              <X className="h-4 w-4" />
            </button>
          )}
        </div>
      </div>
    </article>
  );
};

/* ------------------------------------------------------------------ */
/* Mode tiles — DATE · CONNECT · DISCOVER · LIVE                        */
/* ------------------------------------------------------------------ */

export const ModeTiles = ({ active, onSelect, compact = false }) => {
  const navigate = useNavigate();
  return (
    <div className="grid grid-cols-4 gap-2 sm:grid-cols-2 sm:gap-3 lg:grid-cols-4" data-testid="mode-tiles">
      {MODES.map(({ id, label, icon: Icon, path, line, accent }) => (
        <button key={id} type="button" data-testid={`mode-tile-${id.toLowerCase()}`}
          onClick={() => (onSelect && id !== "LIVE" ? onSelect(id) : navigate(path))}
          className={cn("group relative flex flex-col items-center overflow-hidden rounded-2xl border bg-[#ffffff] px-1 py-3 text-center transition-all duration-300 active:scale-95 sm:items-start sm:rounded-3xl sm:text-left sm:hover:-translate-y-0.5",
            compact ? "sm:p-4" : "sm:p-5 lg:p-6",
            active === id ? cn(accent.active, "shadow-[0_20px_40px_-28px_rgba(26,21,9,0.45)]") : cn("border-[#1a1509]/[0.07]", accent.hover))}>
          <span className={cn("grid h-9 w-9 place-items-center rounded-xl sm:h-10 sm:w-10 sm:rounded-2xl", accent.chip)}>
            <Icon className="h-5 w-5" />
          </span>
          <p className="mt-2 text-[11px] font-bold uppercase tracking-[0.1em] text-slate-100 sm:mt-4 sm:text-sm sm:tracking-[0.18em]">{label}</p>
          {!compact && <p className="mt-1 hidden text-[13px] text-slate-400 sm:block">{line}</p>}
        </button>
      ))}
    </div>
  );
};

/* ------------------------------------------------------------------ */
/* Profile completeness                                                */
/* ------------------------------------------------------------------ */

export const CompletenessCard = ({ completeness, className }) => {
  if (!completeness || completeness.percent >= 100) return null;
  return (
    <div data-testid="profile-completeness" className={cn("rounded-3xl border border-gold/25 bg-[#ffffff] p-5", className)}>
      <div className="flex items-center justify-between gap-4">
        <p className="text-sm font-semibold text-slate-100">Your profile is {completeness.percent}% complete</p>
        <span className="text-xs text-slate-500">Better profiles, better people</span>
      </div>
      <div className="progress-track mt-3 h-2 overflow-hidden rounded-full">
        <div className="progress-fill h-full rounded-full transition-all duration-700" style={{ width: `${completeness.percent}%` }} />
      </div>
      <ul className="mt-4 flex flex-wrap gap-2">
        {completeness.missing.slice(0, 4).map((m) => (
          <li key={m.key}>
            <Link to={m.path} data-testid={`completeness-${m.key}`}
              className="inline-flex rounded-full border border-dashed border-gold/40 px-3 py-1.5 text-[12px] font-medium text-gold-deep hover:bg-gold/[0.08]">
              + {m.label}
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
};

export const SectionTitle = ({ title, subtitle, action }) => (
  <div className="mb-4 flex items-end justify-between gap-4">
    <div>
      <h2 className="text-xl font-semibold tracking-tight text-slate-100 sm:text-2xl">{title}</h2>
      {subtitle && <p className="mt-1 text-sm text-slate-500">{subtitle}</p>}
    </div>
    {action}
  </div>
);

export const PeopleGrid = ({ people, onRemove, mode, empty, testId }) => {
  const [hidden, setHidden] = useState([]);
  const visible = (people || []).filter((p) => !hidden.includes(p.alexander_id));
  if (!visible.length) return empty || null;
  return (
    <div data-testid={testId} className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4">
      {visible.map((p) => (
        <PersonCard key={p.alexander_id} person={p} mode={mode}
          onRemove={onRemove === false ? undefined : (id) => { setHidden((h) => [...h, id]); onRemove?.(id); }} />
      ))}
    </div>
  );
};
