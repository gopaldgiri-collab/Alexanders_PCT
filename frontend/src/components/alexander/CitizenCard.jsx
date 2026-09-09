import React from "react";
import { Link } from "react-router-dom";
import { MapPin, Lock } from "lucide-react";
import { AvatarOrb } from "@/components/alexander/AvatarOrb";
import { BadgeRow } from "@/components/alexander/BadgeChip";
import { PresenceDot } from "@/components/alexander/PresenceDot";
import { RelationshipActions } from "@/components/alexander/RelationshipActions";
import { formatAlexCompact } from "@/lib/format";

/** A citizen is a digital life — not just a social profile. */
export const CitizenCard = ({ citizen, onChanged, compact = false }) => {
  if (!citizen) return null;
  const { alexander_id: alexanderId } = citizen;
  const lifestyle = citizen.lifestyle;

  return (
    <article data-testid={`citizen-card-${alexanderId}`}
      className="group flex h-full flex-col rounded-lg border border-white/[0.07] bg-[rgba(18,18,26,0.6)] p-5 transition-all duration-300 hover:-translate-y-1 hover:border-gold/30">
      <div className="flex items-start gap-4">
        <Link to={`/citizen/${alexanderId}`} aria-label={`Open ${alexanderId}`}>
          <AvatarOrb src={citizen.avatar_url} size="md" testId={`citizen-avatar-${alexanderId}`} />
        </Link>
        <div className="min-w-0 flex-1">
          <Link to={`/citizen/${alexanderId}`}
            className="mono block truncate text-sm text-gold-light hover:underline"
            data-testid={`citizen-link-${alexanderId}`}>
            {alexanderId}
          </Link>
          <p className="mt-1 truncate text-xs text-slate-400">
            {citizen.digital_title || (citizen.private ? "Private Citizen" : "Citizen of Alexander")}
          </p>
          <div className="mt-2 flex flex-wrap items-center gap-3">
            {citizen.presence && (
              <PresenceDot status={citizen.presence} testId={`citizen-presence-${alexanderId}`} />
            )}
            {citizen.location?.city && (
              <span className="mono inline-flex items-center gap-1 text-[10px] uppercase tracking-[0.16em] text-slate-500">
                <MapPin className="h-3 w-3" aria-hidden="true" /> {citizen.location.city}
              </span>
            )}
            {(citizen.private || citizen.limited) && (
              <span className="mono inline-flex items-center gap-1 text-[10px] uppercase tracking-[0.16em] text-slate-600">
                <Lock className="h-3 w-3" aria-hidden="true" />
                {citizen.private ? "Private" : "Limited"}
              </span>
            )}
          </div>
        </div>
      </div>

      {citizen.badges?.length > 0 && <BadgeRow badges={citizen.badges} max={3} className="mt-4" />}

      {lifestyle && !compact && (
        <dl className="mt-5 grid grid-cols-3 gap-3 border-t border-white/5 pt-4">
          <div>
            <dt className="mono text-[9px] uppercase tracking-[0.16em] text-slate-600">Portfolio</dt>
            <dd className="mono mt-1 text-xs text-gold-light"
              data-testid={`citizen-portfolio-${alexanderId}`}>
              {formatAlexCompact(lifestyle.digital_portfolio)}
            </dd>
          </div>
          <div>
            <dt className="mono text-[9px] uppercase tracking-[0.16em] text-slate-600">Assets</dt>
            <dd className="mono mt-1 text-xs text-slate-300">{lifestyle.assets ?? 0}</dd>
          </div>
          <div>
            <dt className="mono text-[9px] uppercase tracking-[0.16em] text-slate-600">Cities</dt>
            <dd className="mono mt-1 text-xs text-slate-300">{lifestyle.cities_visited ?? 0}</dd>
          </div>
        </dl>
      )}

      <div className="mt-5 flex-1" />
      <RelationshipActions alexanderId={alexanderId} relationship={citizen.relationship}
        onChanged={onChanged} size="sm" />
    </article>
  );
};

export const CitizenRow = ({ citizen }) => {
  if (!citizen) return null;
  return (
    <Link to={`/citizen/${citizen.alexander_id}`}
      data-testid={`citizen-row-${citizen.alexander_id}`}
      className="flex items-center gap-3 rounded-lg border border-transparent px-2 py-2 transition-colors hover:border-white/10 hover:bg-white/[0.03]">
      <AvatarOrb src={citizen.avatar_url} size="sm" testId={`citizen-row-avatar-${citizen.alexander_id}`} />
      <div className="min-w-0 flex-1">
        <p className="mono truncate text-xs text-gold-light">{citizen.alexander_id}</p>
        <p className="truncate text-[11px] text-slate-500">
          {citizen.digital_title || (citizen.private ? "Private Citizen" : "Citizen")}
          {citizen.location?.city ? ` · ${citizen.location.city}` : ""}
        </p>
      </div>
      {citizen.presence && <PresenceDot status={citizen.presence} label="" />}
    </Link>
  );
};
