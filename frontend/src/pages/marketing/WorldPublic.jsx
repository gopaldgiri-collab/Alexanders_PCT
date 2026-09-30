import React from "react";
import { RelatedLinks } from "@/pages/marketing/SeoPages";
import { PublicShell } from "@/components/marketing/PublicShell";
import {
  ClosingCta, DisclaimerNote, LuxCard, PrimaryCta, Section, SectionIntro, Shot,
} from "@/components/marketing/MarketingUI";
import { Reveal } from "@/components/marketing/Motion";
import {
  ALEX_DISCLAIMER, FEATURED_CITIES, MARKETING_IMAGES, WORLD_HIERARCHY,
} from "@/constants/marketing";

export default function WorldPublic() {
  return (
    <PublicShell seo={{
      title: "Explore the Alexander World — Cities, Places & Travel | Alexanders.life",
      description:
        "Countries, cities, districts, places and buildings. Travel the Alexander world, choose where you live and own an address in the cities everyone knows.",
      image: MARKETING_IMAGES.globe,
      path: "/world",
    }}>
      <Section className="pt-14">
        <div className="grid gap-12 lg:grid-cols-12 lg:items-end">
          <div className="lg:col-span-7">
            <SectionIntro level={1} eyebrow="The world"
              title="Explore the world together."
              lead="Pune, Mumbai, Dubai, London, New York and more — cities full of people to meet, places to go and experiences to share. Visit, live, host and explore together." />
          </div>
          <Reveal delay={120} className="lg:col-span-5">
            <div className="lux-card rounded-2xl p-6">
              <p className="eyebrow">Travel</p>
              <p className="display mt-3 text-xl text-slate-100">
                Wake up in one city. Work in another. Own something in a third.
              </p>
            </div>
          </Reveal>
        </div>

        <Reveal className="mt-14">
          <Shot src={MARKETING_IMAGES.globe} alt="The world seen from above at night"
            ratio="aspect-[16/9]" priority>
            <div className="absolute inset-x-0 bottom-0 p-6 sm:p-10">
              <p className="mono text-[10px] uppercase tracking-[0.22em] text-gold-pale">
                Country · City · District · Place · Building · Asset
              </p>
            </div>
          </Shot>
        </Reveal>
      </Section>

      <Section tone="tint">
        <SectionIntro eyebrow="Geography" title="Six layers deep."
          lead="Each layer contains the next. The deeper you go, the more specific ownership becomes." />
        <div className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {WORLD_HIERARCHY.map((level, index) => (
            <Reveal key={level.label} delay={index * 50}>
              <LuxCard className="h-full">
                <p className="mono text-[10px] uppercase tracking-[0.2em] text-gold-deep">
                  Level {String(index + 1).padStart(2, "0")}
                </p>
                <h3 className="display mt-3 text-lg text-slate-100">{level.label}</h3>
                <p className="mt-2 text-sm text-slate-400">{level.copy}</p>
              </LuxCard>
            </Reveal>
          ))}
        </div>
      </Section>

      <Section>
        <SectionIntro eyebrow="Cities" title="Addresses worth talking about."
          lead="The world grows as its people do. These are some of the cities Alexanders meet in." />
        <div className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURED_CITIES.map((city, index) => (
            <Reveal key={city.name} delay={index * 50}>
              <div className="group flex items-center justify-between gap-4 rounded-2xl border border-gold/20 bg-surface p-6 transition-all duration-300 hover:-translate-y-1 hover:border-gold/45 motion-reduce:hover:translate-y-0">
                <div>
                  <h3 className="display text-xl text-slate-100">{city.name}</h3>
                  <p className="mt-1.5 text-sm text-slate-400">{city.note}</p>
                </div>
                <span className="mono text-[10px] uppercase tracking-[0.18em] text-gold-deep">City</span>
              </div>
            </Reveal>
          ))}
        </div>
        <Reveal className="mt-12">
          <PrimaryCta testId="world-cta-become" />
        </Reveal>
      </Section>

      <Section className="!py-8"><RelatedLinks from="/world" /></Section>
      <ClosingCta headline="The map is already drawn." subline="Your address is not."
        supporting="Choose a city, choose a home, and start living somewhere new." />
      <Section className="!py-0 pb-16"><DisclaimerNote>{ALEX_DISCLAIMER}</DisclaimerNote></Section>
    </PublicShell>
  );
}
