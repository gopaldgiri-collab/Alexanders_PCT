import React from "react";
import { PublicShell } from "@/components/marketing/PublicShell";
import {
  ClosingCta, DisclaimerNote, PrimaryCta, Section, SectionIntro, Shot,
} from "@/components/marketing/MarketingUI";
import { Reveal } from "@/components/marketing/Motion";
import { ALEX_DISCLAIMER, MARKETING_IMAGES } from "@/constants/marketing";

const BELIEFS = [
  { title: "Imagination should not be means-tested.", copy: "The ability to imagine a bigger life has nothing to do with a bank balance." },
  { title: "Everybody starts at the same line.", copy: "One million ALEX, a new name and nothing else. What happens next is skill, taste and effort." },
  { title: "A world needs people.", copy: "Ownership only means something when somebody else recognises it." },
  { title: "Anonymity is a feature.", copy: "You are an Alexander here. Your real-world identity stays yours." },
];

export default function About() {
  return (
    <PublicShell seo={{
      title: "About — Alexanders.life",
      description:
        "Alexanders.life was built around one idea: what if people could experience the freedom, ambition and possibilities of extreme wealth without needing to be extremely wealthy in real life?",
      image: MARKETING_IMAGES.penthouse,
      path: "/about",
    }}>
      <Section className="pt-14">
        <SectionIntro eyebrow="About" title="Why Alexanders?"
          lead="Alexanders.life was created around a simple idea: what if people could experience the freedom, ambition and possibilities of extreme wealth without needing to be extremely wealthy in real life?" />
        <Reveal delay={120} className="mt-10 max-w-3xl">
          <p className="text-base leading-relaxed text-slate-400">
            This is a digital world for imagination, competition, creation, ownership and social
            life. You arrive with a generated name and one million ALEX. You choose a city, find a
            home, take on work, learn something, make something, sell something, meet somebody,
            hire somebody, buy the thing you could never buy — and slowly become a name other
            citizens recognise.
          </p>
          <p className="display mt-8 text-2xl leading-snug text-slate-100 sm:text-3xl">
            It is not about pretending to be rich.
            <span className="gold-text"> It is about finding out what you would do with the room.</span>
          </p>
        </Reveal>
        <Reveal delay={180} className="mt-14">
          <Shot src={MARKETING_IMAGES.penthouse} alt="A residence overlooking the city at golden hour"
            ratio="aspect-[16/9]" priority />
        </Reveal>
      </Section>

      <Section tone="tint">
        <SectionIntro eyebrow="What we believe" title="Four ideas the world is built on." />
        <div className="mt-12 grid gap-4 sm:grid-cols-2">
          {BELIEFS.map((belief, index) => (
            <Reveal key={belief.title} delay={index * 60}>
              <div className="h-full rounded-2xl border border-gold/20 bg-surface p-7">
                <p className="mono text-[10px] uppercase tracking-[0.2em] text-gold-deep">
                  {String(index + 1).padStart(2, "0")}
                </p>
                <h3 className="display mt-3 text-lg leading-snug text-slate-100">{belief.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-400">{belief.copy}</p>
              </div>
            </Reveal>
          ))}
        </div>
        <Reveal className="mt-12">
          <PrimaryCta testId="about-cta-become" />
        </Reveal>
      </Section>

      <ClosingCta />
      <Section className="!py-0 pb-16"><DisclaimerNote>{ALEX_DISCLAIMER}</DisclaimerNote></Section>
    </PublicShell>
  );
}
