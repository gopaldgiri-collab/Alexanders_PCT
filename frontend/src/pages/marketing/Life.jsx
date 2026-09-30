import React from "react";
import { RelatedLinks } from "@/pages/marketing/SeoPages";
import { PublicShell } from "@/components/marketing/PublicShell";
import {
  ClosingCta, DisclaimerNote, LuxCard, PrimaryCta, Section, SectionIntro, Shot,
} from "@/components/marketing/MarketingUI";
import { Reveal } from "@/components/marketing/Motion";
import { ALEX_DISCLAIMER, LIFE_CARDS, MARKETING_IMAGES } from "@/constants/marketing";

export default function Life() {
  return (
    <PublicShell seo={{
      title: "Build Your Digital Life — Homes, Travel & Work | Alexanders.life",
      description:
        "A home, a city, people, a career, a business, a collection, a reputation and a legacy. Live the digital life you imagined inside Alexanders.life.",
      image: MARKETING_IMAGES.villa,
      path: "/life",
    }}>
      <Section className="pt-14">
        <SectionIntro level={1} eyebrow="Your life"
          title="Your digital life is bigger when you share it."
          lead="Homes, travel, work, businesses, experiences and the things you own — all of it better with the people you meet on Alexanders.life." />
        <Reveal className="mt-14">
          <Shot src={MARKETING_IMAGES.villa} alt="A luxury villa with a pool" ratio="aspect-[16/9]" priority />
        </Reveal>
      </Section>

      <Section tone="tint">
        <SectionIntro eyebrow="Eight parts of a life" title="All of it yours to choose." />
        <div className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {LIFE_CARDS.map((card, index) => (
            <Reveal key={card.title} delay={index * 50}>
              <LuxCard className="h-full" testId={`life-${card.title.toLowerCase().replace(/\s+/g, "-")}`}>
                <p className="mono text-[10px] uppercase tracking-[0.2em] text-gold-deep">
                  {String(index + 1).padStart(2, "0")}
                </p>
                <h3 className="display mt-3 text-lg text-slate-100">{card.title}</h3>
                <p className="mt-2 text-sm text-slate-400">{card.copy}</p>
              </LuxCard>
            </Reveal>
          ))}
        </div>
      </Section>

      <Section>
        <div className="grid gap-12 lg:grid-cols-12 lg:items-center">
          <Reveal className="lg:col-span-6">
            <Shot src={MARKETING_IMAGES.society} alt="Elegant citizens at a gathering" ratio="aspect-[4/3]" />
          </Reveal>
          <div className="lg:col-span-6">
            <SectionIntro eyebrow="The point of it all"
              title="A life is made of people, not possessions."
              lead="Meet people, connect, chat, do things together, work together and build relationships that last." />
            <Reveal className="mt-10">
              <PrimaryCta testId="life-cta-become" />
            </Reveal>
          </div>
        </div>
      </Section>

      <Section className="!py-8"><RelatedLinks from="/life" /></Section>
      <ClosingCta headline="Your real life has limits." subline="This one doesn't."
        supporting="Choose a home, choose a city, choose who you become." />
      <Section className="!py-0 pb-16"><DisclaimerNote>{ALEX_DISCLAIMER}</DisclaimerNote></Section>
    </PublicShell>
  );
}
