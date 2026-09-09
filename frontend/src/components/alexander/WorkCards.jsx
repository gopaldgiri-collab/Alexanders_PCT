import React from "react";
import { Link } from "react-router-dom";
import { ArrowUpRight, Sparkles, Star } from "lucide-react";
import { formatAlexCompact } from "@/lib/format";
import { cn } from "@/lib/utils";

/** Compact metric tile — dense information, luxury restraint. */
export const StatTile = ({ label, value, hint, accent = false, testId }) => (
  <div data-testid={testId}
    className={cn("rounded-xl border p-4",
      accent ? "border-gold/25 bg-gold/[0.07]" : "border-white/[0.08] bg-white/[0.02]")}>
    <p className="eyebrow">{label}</p>
    <p className={cn("mono mt-2 text-lg font-semibold", accent ? "text-gold-deep" : "text-slate-100")}>
      {value}
    </p>
    {hint && <p className="mt-1 text-[11px] text-slate-500">{hint}</p>}
  </div>
);

export const SectionHeading = ({ eyebrow, title, action }) => (
  <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
    <div>
      {eyebrow && <p className="eyebrow mb-1.5">{eyebrow}</p>}
      <h2 className="display text-xl text-slate-100">{title}</h2>
    </div>
    {action}
  </div>
);

export const GoldButton = ({ children, className, ...props }) => (
  <button type="button" {...props}
    className={cn(
      "mono inline-flex items-center justify-center gap-2 rounded-full bg-gold px-5 py-2.5 text-[11px] font-semibold uppercase tracking-[0.16em] text-obsidian transition-all duration-200 hover:bg-gold-muted active:scale-95 disabled:opacity-50",
      className)}>
    {children}
  </button>
);

export const QuietButton = ({ children, className, ...props }) => (
  <button type="button" {...props}
    className={cn(
      "mono inline-flex items-center justify-center gap-2 rounded-full border border-gold/30 px-5 py-2.5 text-[11px] font-semibold uppercase tracking-[0.16em] text-gold-light transition-colors hover:border-gold/70 disabled:opacity-50",
      className)}>
    {children}
  </button>
);

/** Skill progression bar. Levels and XP always come from the server. */
export const SkillProgress = ({ skill, compact = false }) => (
  <div data-testid={`skill-${skill.skill_code}`} className="space-y-1.5">
    <div className="flex items-baseline justify-between gap-3">
      <span className="truncate text-sm text-slate-200">{skill.label}</span>
      <span className="mono shrink-0 text-[10px] uppercase tracking-[0.14em] text-gold-light">
        {skill.level_name} · L{skill.level}
      </span>
    </div>
    <div className="progress-track h-1.5 w-full overflow-hidden rounded-full">
      <div className="progress-fill h-full rounded-full transition-all duration-500"
        style={{ width: `${skill.percent}%` }} />
    </div>
    {!compact && (
      <p className="mono text-[10px] text-slate-500">
        {skill.xp.toLocaleString()} XP
        {skill.xp_for_next_level ? ` / ${skill.xp_for_next_level.toLocaleString()}` : " · Legendary"}
      </p>
    )}
  </div>
);

const TYPE_LABEL = {
  TASK: "Task", FREELANCE: "Freelance", PROJECT: "Project", CONTRACT: "Contract",
};

export const WorkCard = ({ listing, onOpen }) => (
  <article data-testid={`work-card-${listing.listing_id}`}
    className="lux-card flex h-full flex-col rounded-2xl p-5 transition-transform duration-300 hover:-translate-y-1">
    <div className="flex items-start justify-between gap-3">
      <span className="mono rounded-full border border-gold/30 px-3 py-1 text-[9px] uppercase tracking-[0.18em] text-gold-light">
        {TYPE_LABEL[listing.work_type] || listing.work_type}
      </span>
      <span className="mono text-[10px] uppercase tracking-[0.14em] text-slate-500">
        {listing.remote ? "Remote" : listing.city}
      </span>
    </div>
    <h3 className="display mt-4 text-base leading-snug text-slate-100">{listing.title}</h3>
    {listing.description && (
      <p className="mt-2 line-clamp-2 text-xs leading-relaxed text-slate-500">{listing.description}</p>
    )}
    <div className="mt-4 flex flex-wrap gap-1.5">
      {listing.skills.slice(0, 3).map((skill) => (
        <span key={skill.skill_code}
          className="rounded-full bg-white/[0.05] px-2.5 py-1 text-[10px] text-slate-400">
          {skill.label}
        </span>
      ))}
    </div>
    <div className="mt-5 flex-1" />
    <div className="flex items-end justify-between gap-3 border-t border-white/[0.07] pt-4">
      <div>
        <p className="eyebrow">Reward</p>
        <p className="mono mt-1 text-base font-semibold text-gold-deep">
          {formatAlexCompact(listing.reward)} ALEX
        </p>
      </div>
      <button type="button" onClick={() => onOpen?.(listing)}
        data-testid={`work-open-${listing.listing_id}`}
        className="mono inline-flex items-center gap-1 text-[10px] uppercase tracking-[0.16em] text-gold-light hover:text-gold-deep">
        {listing.is_mine ? "Manage" : listing.my_application_status ? "Applied" : "View"}
        <ArrowUpRight className="h-3 w-3" aria-hidden="true" />
      </button>
    </div>
  </article>
);

export const ProductCard = ({ product, onOpen }) => (
  <article data-testid={`product-card-${product.product_id}`}
    className="lux-card flex h-full flex-col rounded-2xl p-5 transition-transform duration-300 hover:-translate-y-1">
    <div className="flex items-center justify-between gap-3">
      <span className="mono rounded-full border border-gold/30 px-3 py-1 text-[9px] uppercase tracking-[0.18em] text-gold-light">
        {String(product.product_type || "").replace(/_/g, " ")}
      </span>
      <span className="mono text-[10px] uppercase tracking-[0.14em] text-slate-500">
        v{product.version}
      </span>
    </div>
    <h3 className="display mt-4 text-base leading-snug text-slate-100">{product.title}</h3>
    {product.description && (
      <p className="mt-2 line-clamp-2 text-xs leading-relaxed text-slate-500">{product.description}</p>
    )}
    <p className="mono mt-3 text-[10px] uppercase tracking-[0.14em] text-slate-500">
      {product.creator_alexander_id} · {product.sales_count} sold
    </p>
    <div className="mt-5 flex-1" />
    <div className="flex items-end justify-between gap-3 border-t border-white/[0.07] pt-4">
      <div>
        <p className="eyebrow">Price</p>
        <p className="mono mt-1 text-base font-semibold text-gold-deep">
          {Number(product.price) === 0 ? "Free" : `${formatAlexCompact(product.price)} ALEX`}
        </p>
      </div>
      <button type="button" onClick={() => onOpen?.(product)}
        data-testid={`product-open-${product.product_id}`}
        className="mono inline-flex items-center gap-1 text-[10px] uppercase tracking-[0.16em] text-gold-light hover:text-gold-deep">
        {product.is_creator ? "Manage" : product.owned ? "Owned" : "Acquire"}
        <ArrowUpRight className="h-3 w-3" aria-hidden="true" />
      </button>
    </div>
  </article>
);

export const AchievementCard = ({ achievement }) => (
  <div data-testid={`achievement-${achievement.achievement_code}`}
    className={cn("rounded-xl border p-4",
      achievement.unlocked ? "border-gold/30 bg-gold/[0.07]" : "border-white/[0.08] bg-white/[0.02]")}>
    <div className="flex items-center gap-2">
      <Star className={cn("h-3.5 w-3.5", achievement.unlocked ? "text-gold" : "text-slate-600")}
        aria-hidden="true" />
      <p className="mono text-[11px] font-semibold uppercase tracking-[0.14em] text-slate-200">
        {achievement.label}
      </p>
    </div>
    <p className="mt-2 text-[11px] leading-relaxed text-slate-500">{achievement.description}</p>
  </div>
);

export const ChallengeCard = ({ challenge, onClaim, busy }) => (
  <div data-testid={`challenge-${challenge.challenge_code}`}
    className="rounded-xl border border-gold/20 bg-gold/[0.05] p-4">
    <div className="flex items-center justify-between gap-3">
      <p className="eyebrow">{challenge.period === "ONCE" ? "Milestone" : challenge.period}</p>
      <Sparkles className="h-3.5 w-3.5 text-gold" aria-hidden="true" />
    </div>
    <p className="mt-2 text-sm font-medium text-slate-100">{challenge.title}</p>
    <p className="mt-1 text-[11px] leading-relaxed text-slate-500">{challenge.description}</p>
    <div className="mt-3 flex items-center justify-between gap-3">
      <span className="mono text-[10px] uppercase tracking-[0.14em] text-gold-light">
        +{challenge.xp} XP · {formatAlexCompact(challenge.alex)} ALEX
      </span>
      {challenge.claimed ? (
        <span className="mono text-[10px] uppercase tracking-[0.14em] text-slate-500">Claimed</span>
      ) : (
        <button type="button" onClick={() => onClaim?.(challenge)} disabled={!challenge.ready || busy}
          data-testid={`challenge-claim-${challenge.challenge_code}`}
          className="mono rounded-full bg-gold px-4 py-1.5 text-[10px] font-semibold uppercase tracking-[0.14em] text-obsidian disabled:opacity-40">
          {challenge.ready ? "Claim" : "Locked"}
        </button>
      )}
    </div>
  </div>
);

export const LeaderboardCard = ({ title, entries = [], suffix = "" }) => (
  <div data-testid={`leaderboard-${title.replace(/\s+/g, "-").toLowerCase()}`}
    className="glass-panel rounded-2xl p-5">
    <p className="eyebrow mb-4">{title}</p>
    {entries.length ? (
      <ol className="space-y-2.5">
        {entries.map((entry, index) => (
          <li key={entry.alexander_id}
            className={cn("flex items-center gap-3", entry.is_self && "rounded-lg bg-gold/[0.08] px-2 py-1")}>
            <span className={cn("mono w-5 text-[11px] font-semibold",
              index === 0 ? "text-gold-deep" : "text-slate-500")}>
              {index + 1}
            </span>
            <Link to={`/citizen/${entry.alexander_id}`}
              className="mono min-w-0 flex-1 truncate text-[11px] text-slate-200 hover:text-gold-light">
              {entry.alexander_id}
            </Link>
            <span className="mono text-[11px] text-gold-light">
              {formatAlexCompact(entry.value)}{suffix}
            </span>
          </li>
        ))}
      </ol>
    ) : (
      <p className="text-[11px] text-slate-500">No ranking yet.</p>
    )}
  </div>
);
