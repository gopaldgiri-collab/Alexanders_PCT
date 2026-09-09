import React from "react";
import { PublicShell } from "@/components/marketing/PublicShell";
import {
  ClosingCta, DisclaimerNote, LuxCard, PrimaryCta, Section, SectionIntro, Shot,
} from "@/components/marketing/MarketingUI";
import { Reveal } from "@/components/marketing/Motion";
import { ALEX_DISCLAIMER, MARKETING_IMAGES, SAMPLE_CITIZENS } from "@/constants/marketing";

const SOCIAL_FEATURES = [
  { title: "Citizens", copy: "Every player is an Alexander with a generated identity." },
  { title: "Connections", copy: "Follow the citizens you admire, connect with the ones you trust." },
  { title: "Social life", copy: "A world is only interesting because of who else is in it." },
  { title: "Messaging", copy: "Private conversations, with blocking and privacy you control." },
  { title: "Reputation", copy: "Earned from what you deliver, never bought." },
  { title: "Careers", copy: "Skills, work history and professional standing." },
  { title: "Businesses", copy: "Founders, teams and companies made of real citizens." },
  { title: "Ownership", copy: "What you hold becomes part of your story." },
];

export default function CitizensPublic() {
  return (
    <PublicShell seo={{
      title: "The Citizens — Alexanders.life",
      description:
        "Meet the Alexanders. Every citizen receives a generated identity and follows a different path: founders, collectors, creators and travellers.",
      image: MARKETING_IMAGES.society,
      path: "/citizens",
    }}>
      <Section className="pt-14">
        <SectionIntro eyebrow="The citizens"
          title="Meet the Alexanders."
          lead="Every person in this world has a story. Every Alexander has a different path." />
        <Reveal className="mt-14">
          <Shot src={MARKETING_IMAGES.society} alt="Citizens gathered at an elegant event"
            ratio="aspect-[16/9]" priority />
        </Reveal>
      </Section>

      <Section tone="tint">
        <SectionIntro eyebrow="Four paths" title="Nobody plays this the same way."
          lead="Illustrative examples of the identities and paths inside the world. No real citizen information is shown on this page." />
        <div className="mt-12 grid gap-4 sm:grid-cols-2">
          {SAMPLE_CITIZENS.map((citizen, index) => (
            <Reveal key={citizen.id} delay={index * 60}>
              <LuxCard className="h-full" testId={`sample-citizen-${citizen.id}`}>
                <div className="flex items-start justify-between gap-4">
                  <div className="min-w-0">
                    <p className="mono truncate text-sm font-semibold text-slate-100">{citizen.id}</p>
                    <p className="eyebrow mt-2">{citizen.path}</p>
                  </div>
                  <span aria-hidden="true"
                    className="mono flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-gold/30 bg-gold/[0.07] text-sm font-semibold text-gold-deep">
                    {citizen.id.split("_")[1]}
                  </span>
                </div>
                <p className="mt-4 text-sm leading-relaxed text-slate-400">{citizen.note}</p>
              </LuxCard>
            </Reveal>
          ))}
        </div>
        <DisclaimerNote className="mt-10 !text-left">
          The identities above are fictional examples created for this page. Real citizen profiles,
          activity and messages stay inside the world and follow each citizen&apos;s own privacy
          settings.
        </DisclaimerNote>
      </Section>

      <Section>
        <SectionIntro eyebrow="Society" title="What it means to be known here." />
        <div className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {SOCIAL_FEATURES.map((feature, index) => (
            <Reveal key={feature.title} delay={index * 45}>
              <div className="h-full rounded-2xl border border-gold/[0.18] bg-surface p-6">
                <h3 className="display text-base text-slate-100">{feature.title}</h3>
                <p className="mt-2 text-sm text-slate-400">{feature.copy}</p>
              </div>
            </Reveal>
          ))}
        </div>
        <Reveal className="mt-12">
          <PrimaryCta testId="citizens-cta-become">Meet the world</PrimaryCta>
        </Reveal>
      </Section>

      <ClosingCta headline="A world is only as interesting as its people."
        subline="Come and be one of them."
        supporting="Follow, connect, message, hire, collaborate and become known." />
      <Section className="!py-0 pb-16"><DisclaimerNote>{ALEX_DISCLAIMER}</DisclaimerNote></Section>
    </PublicShell>
  );
}
