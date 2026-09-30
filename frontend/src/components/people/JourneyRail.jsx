import { Link } from "react-router-dom";
import { Check } from "lucide-react";
import { cn } from "@/lib/utils";

/**
 * The Alexanders.life journey, made visible:
 * Discover → Profile → Connect → Chat → Common interest → Ideas → Invite → Experience → Relationship
 */
export const JourneyRail = ({ journey = {}, relationship = {}, alexanderId }) => {
  const connected = journey.connected || relationship?.connection_status === "ACCEPTED";
  const steps = [
    { key: "discover", label: "Discover", done: true },
    { key: "profile", label: "View profile", done: true },
    { key: "connect", label: "Connect", done: connected, partial: journey.requested },
    { key: "chat", label: "Chat", done: journey.chatted, to: `/messages?citizen=${alexanderId}` },
    { key: "common", label: "Common interest", done: journey.common_interest },
    { key: "ideas", label: "Date & experience ideas", done: journey.invited, anchor: "date-ideas" },
    { key: "invite", label: "Invite", done: journey.invited },
    { key: "experience", label: "Experience", done: journey.shared_experience > 0 },
    { key: "relationship", label: "Relationship", done: connected && journey.shared_experience > 0 },
  ];
  const next = steps.find((s) => !s.done);
  return (
    <section data-testid="journey-rail" className="rounded-3xl border border-[#1a1509]/[0.07] bg-[#ffffff] p-5 sm:p-6">
      <div className="mb-4 flex flex-wrap items-end justify-between gap-2">
        <h2 className="text-[13px] font-bold uppercase tracking-[0.16em] text-gold-deep">Your journey together</h2>
        {next && <p className="text-[12px] text-slate-500">Next step: <span className="font-semibold text-slate-200">{next.label}</span></p>}
      </div>
      <ol className="flex gap-2 overflow-x-auto pb-1">
        {steps.map((s, i) => {
          const body = (
            <span className={cn("flex items-center gap-1.5 whitespace-nowrap rounded-full border px-3 py-1.5 text-[12px] font-medium",
              s.done ? "border-gold/50 bg-gold/[0.12] text-gold-deep"
                : s === next ? "border-[#1a1509]/30 bg-[#faf7f1] text-slate-100"
                  : s.partial ? "border-dashed border-gold/50 text-slate-400" : "border-[#1a1509]/10 text-slate-500")}>
              {s.done ? <Check className="h-3.5 w-3.5" /> : <span className="text-[10px] opacity-70">{i + 1}</span>}{s.label}
            </span>
          );
          return (
            <li key={s.key} data-testid={`journey-step-${s.key}`}>
              {s.to && s === next ? <Link to={s.to}>{body}</Link>
                : s.anchor && s === next ? <button type="button" onClick={() => document.querySelector(`[data-testid="${s.anchor}"]`)?.scrollIntoView({ behavior: "smooth" })}>{body}</button>
                  : body}
            </li>
          );
        })}
      </ol>
    </section>
  );
};
