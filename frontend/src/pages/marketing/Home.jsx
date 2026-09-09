import React from "react";
import { Link } from "react-router-dom";
import {
  Briefcase, Building2, Globe2, Handshake, Home, Landmark, Sparkles, TrendingUp,
} from "lucide-react";
import { PublicShell } from "@/components/marketing/PublicShell";
import {
  AssetShowcaseCard, ClosingCta, DisclaimerNote, FlowRail, LuxCard, PrimaryCta, Section,
  SectionIntro, SecondaryCta, Shot, Timeline,
} from "@/components/marketing/MarketingUI";
import { CountUp, Reveal } from "@/components/marketing/Motion";
import {
  ALEX_DISCLAIMER, EMPIRE_TIMELINE, FIRST_MILLION_FLOW, LIFE_SEQUENCE, MARKETING_IMAGES,
  SHOWCASE_ASSETS, WORLD_HIERARCHY,
} from "@/constants/marketing";

const SEQUENCE_ICONS = [Home, Globe2, Briefcase, Sparkles, Handshake, Building2, Landmark, TrendingUp];

const STORY = [
  "I enter Alexanders.life.",
  "I receive 1,000,000 ALEX.",
  "I choose my identity.",
  "I explore the world.",
  "I buy my first home.",
  "I meet people.",
  "I get work.",
  "I earn.",
  "I build something.",
  "I start a company.",
  "I hire people.",
  "I buy more property.",
  "I become known.",
  "I build an empire.",
];

export default function Home() {
  return (
    <PublicShell
      seo={{
        title: "Alexanders.life — Be Alexander. Own Your World.",
        description:
          "Enter Alexanders.life, a digital world where you can build wealth, own digital property, start businesses, create products, travel, connect and build your own empire.",
        image: MARKETING_IMAGES.heroCity,
        path: "/",
        structuredData: {
          "@context": "https://schema.org",
          "@type": "WebSite",
          name: "Alexanders.life",
          url: "https://alexanders.life",
          description:
            "A digital-life world where every citizen becomes an Alexander, starts with 1,000,000 ALEX and builds a digital empire.",
        },
      }}>

      {/* ---------------------------------------------------------------- HERO */}
      <section className="px-4 pb-6 pt-10 sm:px-6 sm:pt-14 lg:px-12">
        <div className="lux-hero mx-auto max-w-[1400px] overflow-hidden rounded-3xl">
          <div className="grid items-center gap-10 px-6 py-14 sm:px-10 sm:py-20 lg:grid-cols-12 lg:gap-14 lg:px-14 lg:py-24">
            <div className="lg:col-span-6">
              <Reveal>
                <p className="eyebrow mb-6">A digital world · alexanders.life</p>
                <h1 className="display text-[2.75rem] leading-[0.95] text-slate-100 sm:text-6xl lg:text-7xl">
                  Be Alexander.
                  <span className="gold-text mt-2 block">Own your world.</span>
                </h1>
              </Reveal>
              <Reveal delay={120}>
                <p className="display mt-8 max-w-lg text-lg leading-snug text-slate-300 sm:text-xl">
                  Your real life has limits.
                  <br />
                  Your digital life doesn&apos;t have to.
                </p>
                <p className="mt-6 max-w-xl text-base leading-relaxed text-slate-400">
                  Enter Alexanders.life — a digital world where you can build your fortune, own
                  property, start businesses, create products, travel the world, meet people and
                  build your own empire.
                </p>
              </Reveal>
              <Reveal delay={220}>
                <div className="mt-10 flex flex-wrap items-center gap-4">
                  <PrimaryCta testId="hero-cta-become" />
                  <SecondaryCta testId="hero-cta-explore" />
                </div>
                <dl className="mt-12 grid max-w-lg grid-cols-3 gap-4 border-t border-gold/20 pt-6">
                  {[
                    ["Start with", "1M ALEX"],
                    ["Your identity", "Alexander_G_21"],
                    ["Your world", "Global"],
                  ].map(([label, value]) => (
                    <div key={label}>
                      <dt className="eyebrow">{label}</dt>
                      <dd className="mono mt-1.5 text-sm font-semibold text-gold-deep">{value}</dd>
                    </div>
                  ))}
                </dl>
              </Reveal>
            </div>

            <Reveal delay={160} className="lg:col-span-6">
              <div className="relative">
                <Shot src={MARKETING_IMAGES.heroCity} alt="A luxury city skyline at golden hour"
                  ratio="aspect-[4/3] sm:aspect-[5/4]" priority />
                <div className="glass-panel absolute -bottom-6 left-4 right-4 rounded-2xl p-4 sm:left-8 sm:right-auto sm:w-72">
                  <p className="eyebrow">Now entering</p>
                  <p className="display mt-1.5 text-base text-slate-100">Your Alexander life</p>
                  <p className="mono mt-2 text-[10px] uppercase tracking-[0.16em] text-slate-500">
                    Property · Work · Business · Society
                  </p>
                </div>
              </div>
            </Reveal>
          </div>
        </div>
      </section>

      {/* -------------------------------------------------- YOUR FIRST MILLION */}
      <Section tone="tint" className="mt-10">
        <div className="grid gap-12 lg:grid-cols-12 lg:items-center">
          <div className="lg:col-span-5">
            <Reveal>
              <p className="eyebrow">Your first million</p>
              <p className="display mt-5 text-4xl leading-none text-gold-deep sm:text-5xl lg:text-6xl"
                data-testid="first-million-counter">
                <CountUp to={1000000} /> <span className="text-slate-100">ALEX</span>
              </p>
            </Reveal>
          </div>
          <div className="lg:col-span-7">
            <SectionIntro
              title="Every Alexander starts with a million."
              lead="You don't need billions to enter the world. Every new Alexander begins with 1,000,000 ALEX. What happens next is up to you." />
          </div>
        </div>
        <div className="mt-14">
          <FlowRail steps={FIRST_MILLION_FLOW} testId="first-million-flow" />
        </div>
      </Section>

      {/* ------------------------------------------ WHAT IF YOU COULD OWN IT ALL */}
      <Section>
        <SectionIntro
          eyebrow="Ownership"
          title="What if you could own it all?"
          lead="In the real world, some dreams are simply out of reach. In Alexander's world, you can try." />
        <div className="mt-14 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {SHOWCASE_ASSETS.map((asset) => (
            <AssetShowcaseCard key={asset.name} asset={asset}
              testId={`showcase-${asset.name.toLowerCase().replace(/\s+/g, "-")}`} />
          ))}
        </div>
        <Reveal className="mt-10 flex flex-wrap items-center gap-4">
          <SecondaryCta to="/properties" testId="own-it-all-properties">See what can be owned</SecondaryCta>
          <p className="text-[11px] text-slate-500">
            Illustrative examples of in-world asset categories. Live listings, prices and ownership
            history live inside the world.
          </p>
        </Reveal>
      </Section>

      {/* -------------------------------------------- MORE THAN A MARKETPLACE */}
      <Section tone="tint">
        <SectionIntro
          eyebrow="This is more than a marketplace"
          title="This is your digital life."
          lead="Alexanders don't simply collect things. They live: they choose a city, take on work, create, meet people, build companies and grow." />
        <div className="mt-14 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {LIFE_SEQUENCE.map((item, index) => {
            const Icon = SEQUENCE_ICONS[index % SEQUENCE_ICONS.length];
            return (
              <Reveal key={item.title} delay={index * 50}>
                <LuxCard className="h-full">
                  <Icon className="h-5 w-5 text-gold-deep" />
                  <h3 className="display mt-4 text-base uppercase tracking-[0.1em] text-slate-100">
                    {item.title}
                  </h3>
                  <p className="mt-2 text-sm text-slate-400">{item.copy}</p>
                </LuxCard>
              </Reveal>
            );
          })}
        </div>
      </Section>

      {/* --------------------------------------------------- BUILD YOUR EMPIRE */}
      <Section>
        <div className="grid gap-14 lg:grid-cols-12 lg:items-start">
          <div className="lg:col-span-5 lg:sticky lg:top-28">
            <SectionIntro
              eyebrow="The long game"
              title={<>Start with nothing.<br />Build an empire.</>}
              lead="One million ALEX and a name nobody knows yet. Everything after that is what you decide to build." />
            <Reveal delay={140} className="mt-10">
              <Shot src={MARKETING_IMAGES.skyscraper} alt="A modern tower seen from below"
                ratio="aspect-[4/5]" />
            </Reveal>
          </div>
          <div className="lg:col-span-7">
            <Timeline items={EMPIRE_TIMELINE} testId="empire-timeline" />
            <Reveal className="mt-12">
              <PrimaryCta testId="empire-cta-become" />
            </Reveal>
          </div>
        </div>
      </Section>

      {/* ------------------------------------------------------- WORLD TEASER */}
      <Section tone="tint">
        <div className="grid gap-12 lg:grid-cols-12 lg:items-center">
          <Reveal className="lg:col-span-6">
            <Shot src={MARKETING_IMAGES.globe} alt="The world seen from above" ratio="aspect-[16/10]" />
          </Reveal>
          <div className="lg:col-span-6">
            <SectionIntro
              eyebrow="The world"
              title="A world with an address for everything."
              lead="Countries, cities, districts, places, buildings and the assets inside them. Travel it, live in it, own part of it." />
            <ul className="mt-10 space-y-3">
              {WORLD_HIERARCHY.map((level, index) => (
                <Reveal key={level.label} delay={index * 50} as="li">
                  <div className="flex items-baseline gap-4 border-b border-gold/15 pb-3">
                    <span className="mono w-8 shrink-0 text-[10px] uppercase tracking-[0.18em] text-gold-deep">
                      {String(index + 1).padStart(2, "0")}
                    </span>
                    <span className="display text-base text-slate-100">{level.label}</span>
                    <span className="ml-auto text-right text-xs text-slate-500">{level.copy}</span>
                  </div>
                </Reveal>
              ))}
            </ul>
            <Reveal className="mt-8">
              <Link to="/world"
                className="mono text-[11px] font-semibold uppercase tracking-[0.16em] text-gold-deep hover:text-gold-muted">
                Explore the world →
              </Link>
            </Reveal>
          </div>
        </div>
      </Section>

      {/* -------------------------------------------------------------- STORY */}
      <Section>
        <SectionIntro align="center" eyebrow="One evening in Alexanders.life"
          title="What does your Alexander life look like?" />
        <div className="mt-14 flex flex-wrap justify-center gap-2.5" data-testid="home-story">
          {STORY.map((line, index) => (
            <Reveal key={line} delay={index * 40}>
              <span className="mono inline-flex items-center rounded-full border border-gold/25 bg-surface px-4 py-2.5 text-[11px] tracking-[0.04em] text-slate-300">
                {line}
              </span>
            </Reveal>
          ))}
        </div>
        <Reveal className="mt-12 text-center">
          <p className="display mx-auto max-w-2xl text-2xl leading-tight text-slate-100 sm:text-3xl">
            Then one day, somebody asks who owns the tower on the waterfront —
            <span className="gold-text"> and the answer is you.</span>
          </p>
        </Reveal>
      </Section>

      <ClosingCta />

      <Section className="!py-0 pb-16">
        <DisclaimerNote>{ALEX_DISCLAIMER}</DisclaimerNote>
      </Section>
    </PublicShell>
  );
}
