import React from "react";
import { PublicShell } from "@/components/marketing/PublicShell";
import {
  ClosingCta, LuxCard, PrimaryCta, SecondaryCta, Section, SectionIntro, Shot,
} from "@/components/marketing/MarketingUI";
import { Reveal } from "@/components/marketing/Motion";
import { ACCENT, PEOPLE_IMAGES, SAMPLE_PEOPLE } from "@/constants/people";
import { SampleProfileCard } from "@/pages/marketing/Home";
import { ExploreLinks } from "@/pages/marketing/SeoPages";
import { cn } from "@/lib/utils";

const PAGE_ACCENT = { discover: ACCENT.discover, dating: ACCENT.date, friendship: ACCENT.connect, experiences: ACCENT.gold };

const PAGES = {
  discover: {
    seo: { title: "Discover People by Interests, City & Intentions — Alexanders.life", description: "Discover people who share your interests, lifestyle and intentions — in your city, nearby or anywhere — with the reasons you might click shown on every profile.", path: "/discover" },
    eyebrow: "Discover", title: "Discover people who get you.",
    lead: "Recommended for you, new people, people in your city, similar interests and people you may know — with the reasons shown, always.",
    image: PEOPLE_IMAGES.friendsTable, showPeople: true,
    points: [
      ["Transparent recommendations", "Shared interests, intentions, broad location, lifestyle and mutual connections. No black-box scores."],
      ["Filters that matter", "Looking for, age, city, interests, lifestyle, languages, travel, career and education."],
      ["Private by design", "Never your precise location. Your date of birth is never shown — only your age, if you choose."],
    ],
  },
  dating: {
    seo: { title: "Dating on Alexanders.life — Intentional, not endless", description: "Find someone special through interests, values, conversation and shared experiences.", path: "/dating" },
    eyebrow: "Date", title: "Find someone special.",
    lead: "Dating on Alexanders.life is intentional. Say what you're here for, show interest in people who fit — and when it's mutual, start a real conversation.",
    image: PEOPLE_IMAGES.dinner, showPeople: true,
    points: [
      ["Opt-in, 18+", "Your dating profile is only visible to other adults who opted in — or only to your connections, if you prefer."],
      ["Say what you want", "Serious relationship, dating, meeting someone, friendship first or casual social connection."],
      ["Matches lead somewhere", "Mutual interest opens a conversation with starters from what you share — then plan a date experience."],
      ["Boundaries respected", "Share your boundaries, control who can message you, and block or report anyone, anywhere."],
    ],
  },
  friendship: {
    seo: { title: "Friendship on Alexanders.life — Friends Who Share Your Interests", description: "Find friends, hobby partners, travel buddies and activity partners who share your interests.", path: "/friendship" },
    eyebrow: "Connect", title: "Make meaningful friendships.",
    lead: "Not looking for romance? Alexanders.life is just as much for friends, travel buddies, hobby partners and people to build things with.",
    image: PEOPLE_IMAGES.friends, showPeople: true,
    points: [
      ["Friends & activity partners", "Find people for football, hiking, coffee, gaming or a new city."],
      ["Networking without the noise", "Meet people through their work, education and what they're building."],
      ["Do things together", "Turn a connection into an experience — join one or create your own."],
    ],
  },
  experiences: {
    seo: { title: "Experiences — Do Something Together on Alexanders.life", description: "Coffee, dinner, movies, music, travel and city adventures to share with the people you meet.", path: "/experiences" },
    eyebrow: "Experiences", title: "Don't just match. Do something together.",
    lead: "☕ Coffee · 🍽 Dinner · 🎬 Movie · 🎵 Music · ✈ Travel · 🏎 Drive · 🌆 Explore a city · 🎮 Digital activity · 🏟 Event · 🎨 Creative",
    image: PEOPLE_IMAGES.cafe, showPeople: false,
    points: [
      ["Popular & happening soon", "Browse what people are planning across the Alexander world."],
      ["People looking for company", "Join someone who'd love company — or ask for some yourself."],
      ["Invite your connections", "Plan an experience and invite a connection or a match in one tap."],
      ["Inside the world", "Dubai → Sky Deck → dinner experience → invite Alexander_R_28."],
    ],
  },
};

export default function MarketingFeaturePage({ page }) {
  const c = PAGES[page];
  const accent = PAGE_ACCENT[page];
  return (
    <PublicShell seo={c.seo}>
      <section className="px-4 pb-16 pt-10 sm:px-6 lg:px-12 lg:pt-16">
        <div className="mx-auto grid max-w-7xl items-center gap-12 lg:grid-cols-2">
          <Reveal>
            <p data-testid={`feature-${page}-eyebrow`} className={cn("eyebrow inline-flex items-center gap-2", accent.text)}>
              <span className={cn("h-1.5 w-1.5 rounded-full", accent.bar)} />{c.eyebrow}
            </p>
            <h1 data-testid={`feature-${page}-title`} className="display mt-5 text-4xl leading-[1.02] text-slate-100 sm:text-6xl">{c.title}</h1>
            <p className="mt-6 max-w-xl text-lg leading-relaxed text-slate-400">{c.lead}</p>
            <div className="mt-8 flex flex-wrap gap-4">
              <PrimaryCta testId={`feature-${page}-join`}>Join Alexanders</PrimaryCta>
              <SecondaryCta testId={`feature-${page}-world`}>Explore the World</SecondaryCta>
            </div>
          </Reveal>
          <Reveal delay={120}><Shot src={c.image} alt={c.title} ratio="aspect-[4/3]" priority className="rounded-3xl" /></Reveal>
        </div>
      </section>
      <Section tone="tint">
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {c.points.map(([title, copy], i) => (
            <Reveal key={title} delay={i * 70}>
              <LuxCard className={cn("h-full rounded-3xl transition-colors", accent.border, accent.hover)}>
                <span className={cn("mb-4 block h-1 w-8 rounded-full", accent.bar)} />
                <h3 className="text-base font-semibold text-slate-100">{title}</h3><p className="mt-2 text-sm leading-relaxed text-slate-400">{copy}</p></LuxCard>
            </Reveal>
          ))}
        </div>
      </Section>
      {c.showPeople && (
        <Section>
          <SectionIntro eyebrow="People like you" title="Profiles with depth." />
          <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {SAMPLE_PEOPLE.map((p, i) => <SampleProfileCard key={p.id} person={p} testId={`feature-sample-${i}`} />)}
          </div>
        </Section>
      )}
      <ExploreLinks from={c.seo.path} />
      <ClosingCta />
    </PublicShell>
  );
}
