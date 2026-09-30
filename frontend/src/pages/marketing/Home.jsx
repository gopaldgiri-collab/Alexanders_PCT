import React from "react";
import { Compass, Crown, Handshake, Heart, MapPin, Sparkles } from "lucide-react";
import { PublicShell } from "@/components/marketing/PublicShell";
import {
  ClosingCta, DisclaimerNote, LuxCard, PrimaryCta, SecondaryCta, Section, SectionIntro, Shot,
} from "@/components/marketing/MarketingUI";
import { Reveal } from "@/components/marketing/Motion";
import { ALEX_DISCLAIMER, MARKETING_IMAGES } from "@/constants/marketing";
import { ACCENT, CITY_IMAGES, PEOPLE_IMAGES, SAMPLE_PEOPLE } from "@/constants/people";
import { cn } from "@/lib/utils";

export const HOME_SEO = {
  title: "Alexanders.life — Meet. Connect. Date. Live.",
  description: "Meet interesting people, make friends, find someone special and explore a digital world together on Alexanders.life.",
  path: "/",
};

const FOUR_WAYS = [
  { icon: Heart, label: "DATE", accent: ACCENT.date, line: "Find someone special.", copy: "Intentional dating built on interests, values and real conversation — never an endless swipe." },
  { icon: Handshake, label: "CONNECT", accent: ACCENT.connect, line: "Make meaningful friendships.", copy: "Friends, travel buddies, hobby partners and people to build things with." },
  { icon: Compass, label: "DISCOVER", accent: ACCENT.discover, line: "Meet interesting people and explore.", copy: "People, cities, experiences and communities — discovered through what you love." },
  { icon: Crown, label: "LIVE", accent: ACCENT.gold, line: "Build your digital life together.", copy: "Travel, homes, work and businesses in a shared digital world." },
];
const JOURNEY = ["Discover", "Connect", "Chat", "Meet", "Experience", "Build relationships"];
const CITIES = [
  { name: "Mumbai", code: "BOM", line: "Sea-face sunsets & late dinners" },
  { name: "Dubai", code: "DXB", line: "Sky-high coffee & desert drives" },
  { name: "London", code: "LON", line: "Galleries, gigs & long walks" },
  { name: "New York", code: "NYC", line: "Rooftops, runs & new friends" },
];

export const SampleProfileCard = ({ person, testId }) => (
  <article data-testid={testId} className="overflow-hidden rounded-3xl border border-gold/20 bg-surface shadow-[0_30px_60px_-40px_rgba(111,82,16,0.55)]">
    <div className="relative aspect-[4/5]">
      <img src={person.image} alt={`${person.id} profile`} loading="lazy" className="h-full w-full object-cover" />
      <div className="absolute inset-0 bg-gradient-to-t from-[rgba(20,14,4,0.8)] via-transparent to-transparent" />
      <span className="absolute left-3 top-3 inline-flex items-center gap-1 rounded-full bg-[#ffffff]/95 px-2.5 py-1 text-[11px] font-semibold text-gold-deep"><Sparkles className="h-3 w-3" /> Good match</span>
      <div className="absolute inset-x-0 bottom-0 p-4 text-[#ffffff]">
        <p className="text-lg font-semibold">{person.id}</p>
        <p className="flex items-center gap-1 text-[13px] opacity-90"><MapPin className="h-3.5 w-3.5" />{person.city}</p>
      </div>
    </div>
    <div className="space-y-3 p-4">
      <p className="text-[13px] font-medium text-slate-400">{person.tags.join(" • ")}</p>
      <p className="text-[13px] text-slate-200"><span className="text-[11px] font-semibold uppercase tracking-[0.16em] text-gold-deep">Looking for </span>{person.looking}</p>
      <div className="rounded-2xl bg-canvas px-3 py-2 text-[12px] text-slate-300"><span className="font-semibold text-gold-deep">You both like: </span>{person.common.join(" • ")}</div>
    </div>
  </article>
);

export default function MarketingHome() {
  return (
    <PublicShell seo={HOME_SEO}>
      {/* Hero */}
      <section className="relative px-4 pb-16 pt-10 sm:px-6 lg:px-12 lg:pb-24 lg:pt-16">
        <div className="mx-auto grid max-w-7xl items-center gap-12 lg:grid-cols-[1.05fr_1fr]">
          <Reveal>
            <p className="eyebrow">Alexanders.life · Meet. Connect. Date. Live.</p>
            <h1 data-testid="home-hero-title" className="display mt-6 text-5xl leading-[0.98] text-slate-100 sm:text-6xl lg:text-7xl">
              MEET YOUR PEOPLE.<br /><span className="gold-text">FIND YOUR WORLD.</span>
            </h1>
            <p className="mt-7 max-w-xl text-lg leading-relaxed text-slate-400">
              Meet interesting people. Make friends. Find someone special. Explore new places and build your digital life together.
            </p>
            <div className="mt-9 flex flex-wrap gap-4">
              <PrimaryCta testId="hero-join">Join Alexanders</PrimaryCta>
              <SecondaryCta testId="hero-explore">Explore the World</SecondaryCta>
            </div>
            <p className="mt-6 text-[12px] text-slate-500">18+ · Free to join · Your private details stay private</p>
          </Reveal>
          <Reveal delay={120} className="relative">
            <div className="grid grid-cols-2 gap-4">
              <Shot src={PEOPLE_IMAGES.friends} alt="Friends laughing over coffee" ratio="aspect-[3/4]" priority className="translate-y-8 rounded-3xl" />
              <Shot src={PEOPLE_IMAGES.sunsetDate} alt="Two people on a sunset dinner date" ratio="aspect-[3/4]" priority className="rounded-3xl" />
            </div>
            <div className="absolute -bottom-6 left-6 flex items-center gap-3 rounded-2xl border border-gold/25 bg-surface px-4 py-3 shadow-xl">
              <Heart className="h-5 w-5 fill-date text-date-deep" />
              <div><p className="text-sm font-semibold text-slate-100">It’s a match</p><p className="text-[12px] text-slate-500">You both like travel & music</p></div>
            </div>
          </Reveal>
        </div>
      </section>

      {/* More than a match */}
      <Section tone="tint">
        <SectionIntro align="center" eyebrow="Connection" title="More than a match."
          lead="Discover people through interests, lifestyle, experiences and genuine conversations." />
      </Section>

      {/* Four ways */}
      <Section>
        <SectionIntro eyebrow="Four ways to experience Alexanders" title="Date. Connect. Discover. Live." />
        <div className="mt-12 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {FOUR_WAYS.map(({ icon: Icon, label, line, copy, accent }, i) => (
            <Reveal key={label} delay={i * 70}>
              <LuxCard testId={`home-mode-${label.toLowerCase()}`} className={cn("h-full rounded-3xl transition-colors", accent.border, accent.hover)}>
                <span className={cn("grid h-11 w-11 place-items-center rounded-2xl", accent.chip)}><Icon className="h-5 w-5" /></span>
                <p className="mt-5 text-sm font-bold tracking-[0.2em] text-slate-100">{label}</p>
                <p className={cn("mt-1 text-base font-semibold", accent.text)}>{line}</p>
                <p className="mt-3 text-sm leading-relaxed text-slate-400">{copy}</p>
              </LuxCard>
            </Reveal>
          ))}
        </div>
      </Section>

      {/* Discover people */}
      <Section tone="tint">
        <SectionIntro eyebrow="Discover people" title="People with depth, not just photos."
          lead="Every profile shows who someone is, what they love and what they're looking for — and exactly why you might click." />
        <div className="mt-12 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {SAMPLE_PEOPLE.map((p, i) => <Reveal key={p.id} delay={i * 70}><SampleProfileCard person={p} testId={`home-sample-${i}`} /></Reveal>)}
        </div>
        <DisclaimerNote className="mt-6">Illustrative profiles.</DisclaimerNote>
      </Section>

      {/* Real connections */}
      <Section>
        <SectionIntro align="center" eyebrow="Real connections" title="From hello to something real." />
        <ol className="mx-auto mt-12 grid max-w-5xl grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6" data-testid="home-journey">
          {JOURNEY.map((step, i) => (
            <Reveal key={step} delay={i * 60} as="li">
              <div className="flex h-full flex-col items-center rounded-2xl border border-gold/20 bg-surface px-3 py-6 text-center">
                <span className="text-[10px] font-semibold tracking-[0.2em] text-slate-500">{String(i + 1).padStart(2, "0")}</span>
                <span className="mt-2 text-sm font-semibold text-gold-deep">{step}</span>
              </div>
            </Reveal>
          ))}
        </ol>
      </Section>

      {/* Explore together */}
      <Section tone="tint">
        <SectionIntro eyebrow="Explore together" title="Don't just match. Do something together."
          lead="Coffee in Dubai. Dinner in Mumbai. A gallery in London. Invite someone to an experience inside the Alexander world." />
        <div className="mt-12 grid grid-cols-2 gap-4 lg:grid-cols-4">
          {CITIES.map((c, i) => (
            <Reveal key={c.code} delay={i * 70}>
              <Shot src={CITY_IMAGES[c.code]} alt={c.name} ratio="aspect-[3/4]" className="rounded-3xl">
                <div className="absolute inset-x-0 bottom-0 p-5 text-[#ffffff]">
                  <p className="text-xl font-semibold">{c.name}</p><p className="text-[13px] opacity-90">{c.line}</p>
                </div>
              </Shot>
            </Reveal>
          ))}
        </div>
      </Section>

      {/* Digital life */}
      <Section>
        <div className="grid items-center gap-12 lg:grid-cols-2">
          <SectionIntro eyebrow="Your digital life" title="Your digital life is bigger when you share it."
            lead="Underneath every connection is a whole world: travel between cities, find a home, work and collaborate, build a business, create and own things you love — with the people you meet." />
          <div className="grid grid-cols-2 gap-4">
            <Shot src={MARKETING_IMAGES.penthouse} alt="A digital home" ratio="aspect-square" className="rounded-3xl" />
            <Shot src={PEOPLE_IMAGES.cafe} alt="Friends at a cafe" ratio="aspect-square" className="translate-y-8 rounded-3xl" />
          </div>
        </div>
      </Section>

      <ClosingCta />
      <DisclaimerNote className="pb-12">{ALEX_DISCLAIMER}</DisclaimerNote>
    </PublicShell>
  );
}
