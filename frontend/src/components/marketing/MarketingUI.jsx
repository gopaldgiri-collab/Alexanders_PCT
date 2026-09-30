/**
 * Presentation primitives for the public marketing website.
 *
 * These components render marketing copy only. They never call the game API,
 * never show real citizen data and never create wallet, asset, economy or
 * authentication behaviour — the calls to action route into the existing
 * registration, login and dashboard routes.
 */
import React from "react";
import { Link } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { Reveal } from "@/components/marketing/Motion";
import { cn } from "@/lib/utils";

/** Where a citizen should be sent: into the world, or into the gates. */
export function useEntryRoutes() {
  const { session } = useAuth();
  const onboarded = session?.account?.onboarding_status === "COMPLETED";
  return {
    authenticated: Boolean(session),
    joinPath: session ? (onboarded ? "/dashboard" : "/onboarding") : "/register",
    joinLabel: session ? "Meet your people" : "Join Alexanders",
    enterPath: session ? (onboarded ? "/dashboard" : "/onboarding") : "/login",
    enterLabel: session ? "Open Alexanders" : "Log in",
  };
}

export const PrimaryCta = ({ children, to, className, testId = "cta-become-an-alexander", size = "lg" }) => {
  const { joinPath, joinLabel } = useEntryRoutes();
  return (
    <Link to={to || joinPath} data-testid={testId}
      className={cn(
        "group mono inline-flex items-center justify-center gap-2 rounded-full bg-gold font-semibold uppercase tracking-[0.16em] text-obsidian shadow-[0_18px_40px_-24px_rgba(111,82,16,0.75)] transition-all duration-200 hover:bg-gold-muted active:scale-95",
        size === "lg" ? "px-8 py-4 text-[11px]" : "px-6 py-3 text-[10px]",
        className,
      )}>
      {children || joinLabel}
      <ArrowRight className="h-4 w-4 transition-transform duration-200 group-hover:translate-x-1 motion-reduce:transition-none" />
    </Link>
  );
};

export const SecondaryCta = ({ children, to = "/world", className, testId = "cta-explore-the-world" }) => (
  <Link to={to} data-testid={testId}
    className={cn(
      "mono inline-flex items-center justify-center gap-2 rounded-full border border-gold/40 bg-surface px-8 py-4 text-[11px] font-semibold uppercase tracking-[0.16em] text-gold-deep transition-all duration-200 hover:border-gold/70 hover:bg-gold/[0.06] active:scale-95",
      className,
    )}>
    {children || "Explore the world"}
  </Link>
);

export const Section = ({ id, children, className, tone = "plain", wide = false }) => (
  <section id={id}
    className={cn(
      "px-4 py-16 sm:px-6 sm:py-20 lg:px-12 lg:py-28",
      tone === "tint" && "bg-gold/[0.05]",
      tone === "ink" && "bg-ink",
      className,
    )}>
    <div className={cn("mx-auto", wide ? "max-w-[1400px]" : "max-w-7xl")}>{children}</div>
  </section>
);

export const SectionIntro = ({ eyebrow, title, lead, align = "left", className, titleClassName, level = 2 }) => {
  const H = level === 1 ? "h1" : "h2";
  return (
  <Reveal className={cn("max-w-3xl", align === "center" && "mx-auto text-center", className)}>
    {eyebrow && <p className="eyebrow mb-5">{eyebrow}</p>}
    {title && (
      <H className={cn("display text-3xl leading-[1.05] text-slate-100 sm:text-4xl lg:text-5xl", titleClassName)}>
        {title}
      </H>
    )}
    {lead && <p className="mt-6 text-base leading-relaxed text-slate-400 sm:text-lg">{lead}</p>}
  </Reveal>
  );
};

/** A soft white card, matching the game's card language. */
export const LuxCard = ({ children, className, testId, tone = "white" }) => (
  <div data-testid={testId}
    className={cn(
      tone === "gold" ? "lux-card" : "glass-panel",
      "rounded-2xl p-6 transition-all duration-300 hover:-translate-y-1 hover:shadow-[0_28px_60px_-32px_rgba(111,82,16,0.4)] motion-reduce:hover:translate-y-0",
      className,
    )}>
    {children}
  </div>
);

/** Cinematic image frame with a restrained zoom on hover. */
export const Shot = ({ src, alt, className, ratio = "aspect-[4/3]", priority = false, children }) => (
  <div className={cn("group relative overflow-hidden rounded-2xl border border-gold/20 bg-parchment", ratio, className)}>
    <img src={src} alt={alt} loading={priority ? "eager" : "lazy"} decoding="async"
      className="h-full w-full object-cover transition-transform duration-[1200ms] ease-out group-hover:scale-[1.04] motion-reduce:transition-none motion-reduce:group-hover:scale-100" />
    <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-[rgba(26,21,9,0.55)] via-transparent to-transparent" />
    {children}
  </div>
);

export const AssetShowcaseCard = ({ asset, testId }) => (
  <Reveal>
    <div data-testid={testId} className="group overflow-hidden rounded-2xl border border-gold/20 bg-surface shadow-[0_1px_2px_rgba(26,21,9,0.04),0_18px_40px_-28px_rgba(26,21,9,0.24)] transition-all duration-300 hover:-translate-y-1 hover:border-gold/45 motion-reduce:hover:translate-y-0">
      <div className="relative aspect-[4/3] overflow-hidden">
        <img src={asset.image} alt={asset.name} loading="lazy" decoding="async"
          className="h-full w-full object-cover transition-transform duration-[1200ms] ease-out group-hover:scale-105 motion-reduce:transition-none motion-reduce:group-hover:scale-100" />
        <span className="mono absolute left-3 top-3 rounded-full border border-gold/40 bg-surface/95 px-2.5 py-1 text-[9px] font-semibold uppercase tracking-[0.18em] text-gold-deep">
          Digital ownership
        </span>
      </div>
      <div className="p-5">
        <p className="eyebrow">{asset.category}</p>
        <h3 className="display mt-2 text-lg text-slate-100">{asset.name}</h3>
        <p className="mono mt-3 text-sm font-semibold text-gold-deep">{asset.value} ALEX</p>
        <p className="mt-1 text-[11px] text-slate-500">Illustrative in-world value</p>
      </div>
    </div>
  </Reveal>
);

/** Horizontal on desktop, vertical on mobile — never overflows. */
export const FlowRail = ({ steps = [], testId }) => (
  <ol data-testid={testId} className="grid grid-cols-2 gap-3 sm:grid-cols-4 xl:grid-cols-8">
    {steps.map((step, index) => (
      <Reveal key={step} delay={index * 60} as="li">
        <div className="flex h-full flex-col items-center justify-center rounded-xl border border-gold/20 bg-surface px-3 py-5 text-center">
          <span className="mono text-[9px] uppercase tracking-[0.2em] text-slate-500">
            {String(index + 1).padStart(2, "0")}
          </span>
          <span className="display mt-2 text-sm uppercase tracking-[0.08em] text-gold-deep">{step}</span>
        </div>
      </Reveal>
    ))}
  </ol>
);

export const StepBlock = ({ index, title, copy, testId }) => (
  <Reveal delay={index * 60}>
    <div data-testid={testId} className="relative rounded-2xl border border-gold/[0.18] bg-surface p-6">
      <span className="mono text-[10px] font-semibold uppercase tracking-[0.24em] text-gold-deep">
        {String(index + 1).padStart(2, "0")}
      </span>
      <h3 className="display mt-3 text-lg text-slate-100">{title}</h3>
      <p className="mt-2 text-sm leading-relaxed text-slate-400">{copy}</p>
    </div>
  </Reveal>
);

/** A vertical timeline with a gold spine that reveals as you scroll. */
export const Timeline = ({ items = [], testId }) => (
  <ol data-testid={testId} className="relative space-y-6 pl-8 sm:pl-10">
    <span aria-hidden="true"
      className="absolute left-[7px] top-2 h-[calc(100%-1rem)] w-px bg-gradient-to-b from-gold via-gold/40 to-transparent sm:left-[11px]" />
    {items.map((item, index) => (
      <Reveal key={item.label} delay={index * 70} as="li" className="relative">
        <span aria-hidden="true"
          className="absolute -left-8 top-2 h-3.5 w-3.5 rounded-full border-2 border-gold bg-parchment sm:-left-10" />
        <p className="display text-lg text-slate-100 sm:text-xl">{item.label}</p>
        <p className="mt-1 text-sm text-slate-400">{item.copy}</p>
      </Reveal>
    ))}
  </ol>
);

export const ClosingCta = ({
  headline = "YOUR PEOPLE ARE OUT THERE.",
  subline = "Find them on Alexanders.life.",
  supporting = "Meet. Connect. Date. Live.",
}) => (
  <section className="px-4 pb-20 sm:px-6 lg:px-12">
    <div className="lux-hero mx-auto max-w-7xl overflow-hidden rounded-3xl px-6 py-16 text-center sm:px-12 sm:py-24">
      <Reveal>
        <p className="eyebrow">Alexanders.life</p>
        <h2 className="display mx-auto mt-6 max-w-3xl text-3xl leading-[1.05] text-slate-100 sm:text-4xl lg:text-5xl">
          {headline}
        </h2>
        <p className="display gold-text mx-auto mt-3 max-w-3xl text-3xl leading-[1.05] sm:text-5xl lg:text-6xl">
          {subline}
        </p>
        <p className="mx-auto mt-8 max-w-xl text-base text-slate-400">{supporting}</p>
        <div className="mt-10 flex flex-wrap items-center justify-center gap-4">
          <PrimaryCta testId="closing-cta-become">Become an Alexander</PrimaryCta>
        </div>
        <p className="mono mt-8 text-[10px] uppercase tracking-[0.26em] text-slate-500">alexanders.life</p>
      </Reveal>
    </div>
  </section>
);

export const DisclaimerNote = ({ children, className }) => (
  <p className={cn("mx-auto max-w-3xl text-center text-[11px] leading-relaxed text-slate-500", className)}>
    {children}
  </p>
);
