import React from "react";
import { PublicShell } from "@/components/marketing/PublicShell";
import {
  ClosingCta, DisclaimerNote, FlowRail, LuxCard, PrimaryCta, Section, SectionIntro, Shot,
} from "@/components/marketing/MarketingUI";
import { Reveal } from "@/components/marketing/Motion";
import { ALEX_DISCLAIMER, BUSINESS_JOURNEY, MARKETING_IMAGES } from "@/constants/marketing";

const CAPABILITIES = [
  "Start a business", "Become founder", "Own equity", "Hire Alexanders", "Post work",
  "Create products", "Sell products", "Build reputation", "Grow your organization",
];

export default function BusinessPublic() {
  return (
    <PublicShell seo={{
      title: "Business — Alexanders.life",
      description:
        "Found a digital company inside Alexanders.life: fund a treasury, hire other Alexanders, post work, publish products and grow a reputation the whole world can see.",
      image: MARKETING_IMAGES.boardroom,
      path: "/business",
    }}>
      <Section className="pt-14">
        <div className="grid gap-12 lg:grid-cols-12 lg:items-center">
          <div className="lg:col-span-6">
            <SectionIntro eyebrow="Business"
              title={<>Don&apos;t just buy.<br />Build.</>}
              lead="Build something and meet people through it — found a company, hire other Alexanders and grow a community around what you make." />
            <Reveal delay={140} className="mt-10 flex flex-wrap gap-3">
              <PrimaryCta testId="business-cta-start">Start your company</PrimaryCta>
            </Reveal>
          </div>
          <Reveal delay={120} className="lg:col-span-6">
            <Shot src={MARKETING_IMAGES.boardroom} alt="A modern boardroom with city views"
              ratio="aspect-[4/3]" priority />
          </Reveal>
        </div>
      </Section>

      <Section tone="tint">
        <SectionIntro eyebrow="The founder's path" title="From an idea to an organization." />
        <div className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {BUSINESS_JOURNEY.map((stage, index) => (
            <Reveal key={stage.title} delay={index * 50}>
              <LuxCard className="h-full">
                <p className="mono text-[10px] uppercase tracking-[0.2em] text-gold-deep">
                  Stage {String(index + 1).padStart(2, "0")}
                </p>
                <h3 className="display mt-3 text-lg text-slate-100">{stage.title}</h3>
                <p className="mt-2 text-sm text-slate-400">{stage.copy}</p>
              </LuxCard>
            </Reveal>
          ))}
        </div>
        <div className="mt-12">
          <FlowRail steps={["Founder", "Team", "Product", "Customers", "Revenue", "Reputation", "Community", "Growth"]}
            testId="business-flow" />
        </div>
      </Section>

      <Section>
        <div className="grid gap-12 lg:grid-cols-12">
          <div className="lg:col-span-5">
            <SectionIntro eyebrow="What a founder can do"
              title="A company, run by you."
              lead="Everything a business needs inside the world: a treasury, a team, work, products, a public profile and a standing that grows with what you deliver." />
          </div>
          <div className="lg:col-span-7">
            <ul className="grid gap-3 sm:grid-cols-2">
              {CAPABILITIES.map((capability, index) => (
                <Reveal key={capability} delay={index * 40} as="li">
                  <div className="flex items-center gap-3 rounded-xl border border-gold/[0.18] bg-surface px-4 py-3.5">
                    <span aria-hidden="true" className="h-1.5 w-1.5 rounded-full bg-gold" />
                    <span className="text-sm text-slate-200">{capability}</span>
                  </div>
                </Reveal>
              ))}
            </ul>
          </div>
        </div>
      </Section>

      <ClosingCta headline="Somewhere in this world, a company is about to be founded."
        subline="Make it yours."
        supporting="Found it, fund it, hire for it and let the world watch it grow." />
      <Section className="!py-0 pb-16">
        <DisclaimerNote>
          Alexander companies are fictional digital organizations inside Alexanders.life. They issue
          no shares or securities and hold no real-world legal standing. {ALEX_DISCLAIMER}
        </DisclaimerNote>
      </Section>
    </PublicShell>
  );
}
