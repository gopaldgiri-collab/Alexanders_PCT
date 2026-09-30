import React from "react";
import { PublicShell } from "@/components/marketing/PublicShell";
import {
  ClosingCta, DisclaimerNote, PrimaryCta, Section, SectionIntro, SecondaryCta, Shot, StepBlock,
} from "@/components/marketing/MarketingUI";
import { Reveal } from "@/components/marketing/Motion";
import { ALEX_DISCLAIMER, HOW_IT_WORKS_STEPS, MARKETING_IMAGES } from "@/constants/marketing";

export default function HowItWorks() {
  return (
    <PublicShell seo={{
      title: "How Alexanders.life Works — Discover, Connect, Chat & Meet",
      description:
        "How Alexanders.life works: create your Alexander identity, discover people through shared interests and cities, connect, chat and plan experiences together.",
      image: MARKETING_IMAGES.penthouse,
      path: "/how-it-works",
    }}>
      <Section className="pt-14">
        <SectionIntro level={1} eyebrow="How it works"
          title="From your first hello to a shared life."
          lead="Create your Alexander → build your profile → choose what you want → discover people → connect → chat → meet → experience → build relationships → live your digital life." />
        <div className="mt-14 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {HOW_IT_WORKS_STEPS.map((step, index) => (
            <StepBlock key={step.step} index={index} title={step.title} copy={step.copy}
              testId={`how-step-${step.step}`} />
          ))}
          <Reveal delay={HOW_IT_WORKS_STEPS.length * 60}>
            <div className="lux-card flex h-full flex-col justify-center rounded-2xl p-8 text-center">
              <p className="eyebrow">And then</p>
              <p className="display gold-text mt-3 text-3xl leading-tight">What will you become?</p>
              <div className="mt-6 flex justify-center">
                <PrimaryCta size="sm" testId="how-cta-become" />
              </div>
            </div>
          </Reveal>
        </div>
      </Section>

      <Section tone="tint">
        <div className="grid gap-12 lg:grid-cols-12 lg:items-center">
          <Reveal className="lg:col-span-6">
            <Shot src={MARKETING_IMAGES.penthouse} alt="A luxury residence overlooking a city"
              ratio="aspect-[4/3]" />
          </Reveal>
          <div className="lg:col-span-6">
            <SectionIntro eyebrow="Your identity"
              title="You choose how much of yourself to bring."
              lead="Every citizen receives a generated Alexander identity — Alexander_G_21, Alexander_M_184 — and your real name is never required to live here." />
            <Reveal className="mt-8 flex flex-wrap gap-3">
              <SecondaryCta to="/citizens" testId="how-cta-citizens">Meet the Alexanders</SecondaryCta>
            </Reveal>
          </div>
        </div>
      </Section>

      <ClosingCta />
      <Section className="!py-0 pb-16"><DisclaimerNote>{ALEX_DISCLAIMER}</DisclaimerNote></Section>
    </PublicShell>
  );
}
