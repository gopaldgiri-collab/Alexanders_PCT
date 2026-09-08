import { resolveMedia } from "@/lib/api";
import { cn } from "@/lib/utils";

const SIZES = { sm: "h-9 w-9", md: "h-14 w-14", lg: "h-24 w-24", xl: "h-32 w-32" };

export const AvatarOrb = ({ src, alt = "Alexander avatar", size = "md", className, testId = "avatar-orb" }) => (
  <span
    data-testid={testId}
    className={cn(
      "relative inline-block shrink-0 overflow-hidden rounded-full border border-gold/30 bg-surface",
      SIZES[size],
      className
    )}
  >
    {src ? (
      <img src={resolveMedia(src)} alt={alt} className="h-full w-full object-cover" />
    ) : (
      <span className="display grid h-full w-full place-items-center text-gold/70">A</span>
    )}
  </span>
);
