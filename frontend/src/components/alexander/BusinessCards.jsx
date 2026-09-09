import React from "react";
import { Link } from "react-router-dom";
import { ArrowUpRight, Building2, MapPin, Star, Users } from "lucide-react";
import { formatAlexCompact } from "@/lib/format";
import { resolveMedia } from "@/lib/api";
import { cn } from "@/lib/utils";

const TIER_TONE = {
  1: "border-white/[0.10] text-slate-400",
  2: "border-gold/20 text-gold-light",
  3: "border-gold/25 text-gold-light",
  4: "border-gold/35 text-gold-deep",
  5: "border-gold/45 text-gold-deep",
  6: "border-gold/60 text-gold-deep",
};

/** Monogram mark — a business identity without borrowing any real-world brand. */
export const BusinessLogoMark = ({ business, size = "md", className }) => {
  const url = resolveMedia(business?.logo_url);
  const initials = (business?.short_name || business?.name || "A")
    .split(/\s+/).slice(0, 2).map((w) => w[0]).join("").toUpperCase();
  const dimension = size === "lg" ? "h-16 w-16 text-lg" : size === "sm" ? "h-9 w-9 text-[11px]" : "h-12 w-12 text-sm";
  return (
    <div className={cn("shrink-0 overflow-hidden rounded-xl border border-gold/25 bg-gold/[0.07]", dimension, className)}>
      {url ? (
        <img src={url} alt="" className="h-full w-full object-cover" />
      ) : (
        <div className="mono flex h-full w-full items-center justify-center font-semibold tracking-[0.08em] text-gold-deep">
          {initials}
        </div>
      )}
    </div>
  );
};

export const BusinessTierBadge = ({ level, label, className, testId }) => (
  <span data-testid={testId}
    className={cn("mono inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[10px] font-semibold uppercase tracking-[0.16em]",
      TIER_TONE[level] || TIER_TONE[1], className)}>
    L{level} · {label}
  </span>
);

export const ReputationMeter = ({ score = 0, label = "Reputation", className }) => (
  <div className={cn("space-y-1.5", className)}>
    <div className="flex items-baseline justify-between gap-3">
      <span className="eyebrow">{label}</span>
      <span className="mono text-[11px] font-semibold text-gold-deep">{score}/100</span>
    </div>
    <div className="progress-track h-1.5 w-full overflow-hidden rounded-full">
      <div className="progress-fill h-full rounded-full transition-all duration-500"
        style={{ width: `${Math.max(0, Math.min(100, score))}%` }} />
    </div>
  </div>
);

export const BusinessCard = ({ business, to, onOpen, testId }) => {
  const body = (
    <>
      <div className="flex items-start gap-3">
        <BusinessLogoMark business={business} />
        <div className="min-w-0 flex-1">
          <div className="flex items-start justify-between gap-2">
            <h3 className="display truncate text-base text-slate-100">{business.name}</h3>
            <ArrowUpRight className="mt-0.5 h-4 w-4 shrink-0 text-gold-light opacity-0 transition-opacity group-hover:opacity-100" />
          </div>
          <p className="mono mt-1 truncate text-[10px] uppercase tracking-[0.16em] text-slate-500">
            {business.category_label || business.category} · {business.business_code}
          </p>
          {business.tagline && (
            <p className="mt-2 line-clamp-2 text-xs text-slate-400">{business.tagline}</p>
          )}
        </div>
      </div>
      <div className="mt-4 flex flex-wrap items-center gap-2">
        <BusinessTierBadge level={business.level} label={business.level_label} />
        {business.headquarters?.city && (
          <span className="mono inline-flex items-center gap-1 text-[10px] uppercase tracking-[0.14em] text-slate-500">
            <MapPin className="h-3 w-3" /> {business.headquarters.city}
          </span>
        )}
        {business.my_role_label && (
          <span className="mono rounded-full border border-white/[0.10] px-2 py-0.5 text-[10px] uppercase tracking-[0.14em] text-slate-400">
            {business.my_role_label}
          </span>
        )}
      </div>
      <div className="mt-4 grid grid-cols-3 gap-2 border-t border-white/[0.06] pt-3">
        <div>
          <p className="eyebrow">Team</p>
          <p className="mono mt-1 flex items-center gap-1 text-sm text-slate-200">
            <Users className="h-3 w-3 text-slate-500" />{business.employees ?? 0}
          </p>
        </div>
        <div>
          <p className="eyebrow">Hiring</p>
          <p className="mono mt-1 text-sm text-slate-200">{business.open_opportunities ?? 0}</p>
        </div>
        <div>
          <p className="eyebrow">Standing</p>
          <p className="mono mt-1 flex items-center gap-1 text-sm text-gold-deep">
            <Star className="h-3 w-3" />{business.reputation ?? 0}
          </p>
        </div>
      </div>
    </>
  );
  const className = "group block rounded-xl border border-white/[0.08] bg-white/[0.02] p-5 text-left transition-all duration-200 hover:border-gold/30";
  if (to) {
    return <Link data-testid={testId} to={to} className={className}>{body}</Link>;
  }
  return (
    <button data-testid={testId} type="button" onClick={onOpen} className={cn(className, "w-full")}>
      {body}
    </button>
  );
};

export const BusinessEmptyState = ({ onCreate }) => (
  <div data-testid="business-empty-state"
    className="rounded-xl border border-gold/20 bg-gold/[0.05] p-8 text-center sm:p-12">
    <Building2 className="mx-auto h-8 w-8 text-gold-deep" />
    <h3 className="display mt-4 text-xl text-slate-100">No business yet</h3>
    <div className="mono mx-auto mt-4 max-w-sm space-y-1 text-[11px] uppercase tracking-[0.16em] text-slate-500">
      <p>You have ALEX.</p>
      <p>You have skills.</p>
      <p>You have a world to explore.</p>
    </div>
    <p className="display mt-4 text-lg text-gold-deep">What will you build?</p>
    {onCreate && (
      <button type="button" onClick={onCreate} data-testid="create-first-business"
        className="mono mt-6 inline-flex items-center justify-center rounded-full bg-gold px-6 py-3 text-[11px] font-semibold uppercase tracking-[0.16em] text-obsidian transition-all hover:bg-gold-muted active:scale-95">
        Create your first business
      </button>
    )}
  </div>
);

export const FinanceTile = ({ label, value, hint, accent = false, testId }) => (
  <div data-testid={testId}
    className={cn("rounded-xl border p-4",
      accent ? "border-gold/25 bg-gold/[0.07]" : "border-white/[0.08] bg-white/[0.02]")}>
    <p className="eyebrow">{label}</p>
    <p className={cn("mono mt-2 text-lg font-semibold", accent ? "text-gold-deep" : "text-slate-100")}>
      {formatAlexCompact(value)}
    </p>
    {hint && <p className="mt-1 text-[11px] text-slate-500">{hint}</p>}
  </div>
);

export const MemberRow = ({ member, actions }) => (
  <div data-testid={`member-${member.member_id}`}
    className="flex flex-wrap items-center justify-between gap-3 border-b border-white/[0.06] py-3 last:border-0">
    <div className="min-w-0">
      <p className="mono truncate text-sm text-slate-200">{member.alexander_id || "Alexander citizen"}</p>
      <p className="mono mt-0.5 text-[10px] uppercase tracking-[0.16em] text-slate-500">
        {member.role_label || member.role}{member.title ? ` · ${member.title}` : ""}
      </p>
    </div>
    <div className="flex items-center gap-3">
      {member.salary !== undefined && (
        <span className="mono text-[11px] text-gold-deep">{formatAlexCompact(member.salary)} ALEX</span>
      )}
      <span className="mono rounded-full border border-white/[0.10] px-2 py-0.5 text-[10px] uppercase tracking-[0.14em] text-slate-400">
        {member.status}
      </span>
      {actions}
    </div>
  </div>
);

export const OwnershipTable = ({ ownership }) => (
  <div className="space-y-1">
    {(ownership?.holders || []).map((holder, index) => (
      <div key={`${holder.holder_alexander_id}-${index}`}
        className="flex items-center justify-between gap-3 border-b border-white/[0.06] py-3 last:border-0">
        <div className="min-w-0">
          <p className="mono truncate text-sm text-slate-200">
            {holder.holder_alexander_id}{holder.is_me ? " · you" : ""}
          </p>
          <p className="mono mt-0.5 text-[10px] uppercase tracking-[0.16em] text-slate-500">
            {holder.role} · {holder.status}
          </p>
        </div>
        <span className="mono text-sm font-semibold text-gold-deep">{holder.percent}%</span>
      </div>
    ))}
    <p className="pt-3 text-[11px] text-slate-500">{ownership?.note}</p>
  </div>
);
