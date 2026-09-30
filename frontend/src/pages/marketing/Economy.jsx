import React from "react";
import { PublicShell } from "@/components/marketing/PublicShell";
import {
  ClosingCta, DisclaimerNote, LuxCard, PrimaryCta, Section, SectionIntro,
} from "@/components/marketing/MarketingUI";
import { CountUp, Reveal } from "@/components/marketing/Motion";
import { ALEX_DISCLAIMER, ECONOMY_STEPS, MARKETING_IMAGES } from "@/constants/marketing";

export default function Economy() {
  return (
    <PublicShell seo={{
      title: "The Economy — Alexanders.life",
      description:
        "Every Alexander starts with 1,000,000 ALEX. Earn through work and creation, buy digital assets, sell, trade and build a digital portfolio inside Alexanders.life.",
      image: MARKETING_IMAGES.heroCity,
      path: "/economy",
    }}>
      <Section className="pt-14">
        <SectionIntro eyebrow="The economy"
          title="Your first million is only the beginning."
          lead="ALEX is the currency of the Alexander world. You earn it, spend it, hold it and build with it — all inside the world." />

        <div className="mt-14 grid gap-5 lg:grid-cols-12">
          <Reveal className="lg:col-span-7">
            <div className="lux-hero flex h-full flex-col justify-center rounded-2xl p-8 sm:p-12">
              <p className="eyebrow">The in-world rate</p>
              <p className="display mt-5 text-3xl leading-tight text-slate-100 sm:text-4xl">
                1 USD <span className="text-gold-deep">=</span>{" "}
                <span className="mono"><CountUp to={1000000} /></span> ALEX
              </p>
              <p className="mt-6 max-w-lg text-sm leading-relaxed text-slate-400">
                A simple in-world conversion concept that makes the scale of the Alexander economy
                easy to imagine. It is a game figure, not a real exchange rate, and no real money
                ever changes hands.
              </p>
            </div>
          </Reveal>
          <Reveal delay={120} className="lg:col-span-5">
            <div className="glass-panel flex h-full flex-col justify-center rounded-2xl p-8">
              <p className="eyebrow">Every new citizen receives</p>
              <p className="mono mt-4 text-3xl font-semibold text-gold-deep sm:text-4xl">
                <CountUp to={1000000} /> ALEX
              </p>
              <p className="mt-4 text-sm text-slate-400">
                Granted once, automatically, to every Alexander. The same starting line for everyone.
              </p>
            </div>
          </Reveal>
        </div>
      </Section>

      <Section tone="tint">
        <SectionIntro eyebrow="How ALEX moves" title="Five things you can do with it." />
        <div className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          {ECONOMY_STEPS.map((step, index) => (
            <Reveal key={step.title} delay={index * 50}>
              <LuxCard className="h-full">
                <p className="mono text-[10px] uppercase tracking-[0.2em] text-gold-deep">
                  {String(index + 1).padStart(2, "0")}
                </p>
                <h3 className="display mt-3 text-lg uppercase tracking-[0.08em] text-slate-100">
                  {step.title}
                </h3>
                <p className="mt-2 text-sm text-slate-400">{step.copy}</p>
              </LuxCard>
            </Reveal>
          ))}
        </div>
      </Section>

      <Section>
        <div className="grid gap-12 lg:grid-cols-12">
          <div className="lg:col-span-6">
            <SectionIntro eyebrow="What this is"
              title="A digital economy for a digital life."
              lead="ALEX exists so citizens can trade, hire, create, own and compete inside one shared world. Nothing more, and deliberately nothing less." />
          </div>
          <Reveal delay={100} className="lg:col-span-6">
            <div className="rounded-2xl border border-gold/25 bg-surface p-8">
              <p className="eyebrow">What this is not</p>
              <ul className="mt-5 space-y-3 text-sm text-slate-400">
                {[
                  "Not real money, and never exchanged for it.",
                  "Not an investment, and never described as one.",
                  "No deposits and no withdrawals.",
                  "No cryptocurrency and no tokens.",
                  "No securities, shares or dividends.",
                  "No real-world property, asset or title.",
                ].map((line) => (
                  <li key={line} className="flex gap-3">
                    <span aria-hidden="true" className="mt-2 h-1 w-1 shrink-0 rounded-full bg-gold" />
                    {line}
                  </li>
                ))}
              </ul>
            </div>
          </Reveal>
        </div>
        <Reveal className="mt-12">
          <PrimaryCta testId="economy-cta-become">Claim your million</PrimaryCta>
        </Reveal>
      </Section>

      <ClosingCta headline="YOUR PEOPLE ARE OUT THERE." subline="Your digital life is bigger when you share it."
        supporting="Earn, buy, sell, trade and build — inside Alexanders.life." />
      <Section className="!py-0 pb-16"><DisclaimerNote>{ALEX_DISCLAIMER}</DisclaimerNote></Section>
    </PublicShell>
  );
}
