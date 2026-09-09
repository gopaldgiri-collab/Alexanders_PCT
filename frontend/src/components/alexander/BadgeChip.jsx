import { Award, Home, Landmark, Compass, Gem } from "lucide-react";
import { cn } from "@/lib/utils";

const ICONS = {
  EARLY_CITIZEN: Award,
  FIRST_HOME: Home,
  PROPERTY_OWNER: Landmark,
  WORLD_EXPLORER: Compass,
  COLLECTOR: Gem,
};

/** Badges are awarded server-side only. The client can never create them. */
export const BadgeChip = ({ badge, className }) => {
  if (!badge) return null;
  const Icon = ICONS[badge.badge_code] || Award;
  return (
    <span
      data-testid={`badge-${badge.badge_code}`}
      title={badge.description || badge.label}
      className={cn(
        "mono inline-flex items-center gap-1.5 rounded-full border border-gold/25 bg-gold/[0.06] px-3 py-1 text-[10px] uppercase tracking-[0.16em] text-gold-light",
        className
      )}
    >
      <Icon className="h-3 w-3" aria-hidden="true" />
      {badge.label}
    </span>
  );
};

export const BadgeRow = ({ badges = [], max = 4, className }) => {
  if (!badges.length) return null;
  return (
    <div className={cn("flex flex-wrap gap-2", className)} data-testid="badge-row">
      {badges.slice(0, max).map((badge) => (
        <BadgeChip key={badge.badge_code} badge={badge} />
      ))}
    </div>
  );
};
