import React from "react";
import { Link } from "react-router-dom";
import { PublicShell } from "@/components/marketing/PublicShell";
import {
  DisclaimerNote, PrimaryCta, Section, SectionIntro,
} from "@/components/marketing/MarketingUI";
import { Reveal } from "@/components/marketing/Motion";
import { ALEX_DISCLAIMER, MARKETING_IMAGES } from "@/constants/marketing";

export default function Contact() {
  return (
    <PublicShell seo={{
      title: "Contact Alexanders.life — Help, Safety & Feedback",
      description: "How to reach the Alexanders.life team, and where to go for help inside the world.",
      image: MARKETING_IMAGES.boardroom,
      path: "/contact",
    }}>
      <Section className="pt-14">
        <SectionIntro level={1} eyebrow="Contact" title="Say something."
          lead="A public contact channel has not been published yet. This page is a placeholder until it is." />
        <Reveal delay={120} className="mt-12 grid gap-4 sm:grid-cols-2 lg:max-w-4xl">
          <div className="rounded-2xl border border-gold/20 bg-surface p-7">
            <p className="eyebrow">Inside the world</p>
            <h3 className="display mt-3 text-lg text-slate-100">Citizen support</h3>
            <p className="mt-2 text-sm leading-relaxed text-slate-400">
              Already an Alexander? Use the settings and reporting tools inside the world for account,
              privacy and moderation matters.
            </p>
            <Link to="/login"
              className="mono mt-5 inline-block text-[11px] font-semibold uppercase tracking-[0.16em] text-gold-deep hover:text-gold-muted">
              Enter world →
            </Link>
          </div>
          <div className="rounded-2xl border border-gold/20 bg-surface p-7">
            <p className="eyebrow">Everything else</p>
            <h3 className="display mt-3 text-lg text-slate-100">Placeholder</h3>
            <p className="mt-2 text-sm leading-relaxed text-slate-400">
              A published contact address, press channel and partnership route will appear here. No
              contact details have been invented for this page.
            </p>
          </div>
        </Reveal>
        <Reveal className="mt-12">
          <PrimaryCta testId="contact-cta-become" />
        </Reveal>
      </Section>
      <Section className="!py-0 pb-16"><DisclaimerNote>{ALEX_DISCLAIMER}</DisclaimerNote></Section>
    </PublicShell>
  );
}
