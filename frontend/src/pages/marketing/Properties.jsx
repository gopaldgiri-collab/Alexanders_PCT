import React from "react";
import { PublicShell } from "@/components/marketing/PublicShell";
import {
  AssetShowcaseCard, ClosingCta, DisclaimerNote, PrimaryCta, Section, SectionIntro, Shot,
} from "@/components/marketing/MarketingUI";
import { Reveal } from "@/components/marketing/Motion";
import { ALEX_DISCLAIMER, MARKETING_IMAGES, PROPERTY_SECTIONS, SHOWCASE_ASSETS } from "@/constants/marketing";

export default function Properties() {
  return (
    <PublicShell seo={{
      title: "Properties — Alexanders.life",
      description:
        "Residences, land, buildings, vehicles, landmarks and digital assets. Build a digital portfolio inside Alexanders.life that tells your story.",
      image: MARKETING_IMAGES.mansion,
      path: "/properties",
    }}>
      <Section className="pt-14">
        <SectionIntro eyebrow="Properties"
          title="Places to live, host and share."
          lead="Part of your digital life: a home to invite friends to, places to host experiences, and things you can own and enjoy together." />
        <Reveal className="mt-14">
          <Shot src={MARKETING_IMAGES.mansion} alt="A grand luxury residence" ratio="aspect-[16/9]" priority>
            <div className="absolute inset-x-0 bottom-0 p-6 sm:p-10">
              <p className="mono text-[10px] uppercase tracking-[0.22em] text-gold-pale">
                Every asset has an owner, a price and a history
              </p>
            </div>
          </Shot>
        </Reveal>
      </Section>

      <Section tone="tint">
        <SectionIntro eyebrow="Categories" title="Six ways to hold something." />
        <div className="mt-12 space-y-6">
          {PROPERTY_SECTIONS.map((section, index) => (
            <Reveal key={section.title} delay={index * 40}>
              <div className="grid overflow-hidden rounded-2xl border border-gold/20 bg-surface lg:grid-cols-12">
                <div className={`relative aspect-[16/10] lg:aspect-auto lg:col-span-5 ${index % 2 ? "lg:order-2" : ""}`}>
                  <img src={section.image} alt={section.title} loading="lazy" decoding="async"
                    className="h-full w-full object-cover" />
                </div>
                <div className="p-7 sm:p-10 lg:col-span-7">
                  <p className="eyebrow">Category {String(index + 1).padStart(2, "0")}</p>
                  <h3 className="display mt-3 text-2xl text-slate-100 sm:text-3xl">{section.title}</h3>
                  <p className="mt-3 max-w-xl text-sm leading-relaxed text-slate-400">{section.copy}</p>
                  <ul className="mt-6 flex flex-wrap gap-2">
                    {section.items.map((item) => (
                      <li key={item}
                        className="mono rounded-full border border-gold/25 px-3 py-1.5 text-[10px] uppercase tracking-[0.14em] text-gold-deep">
                        {item}
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            </Reveal>
          ))}
        </div>
      </Section>

      <Section>
        <SectionIntro eyebrow="A portfolio" title="What a collection can look like."
          lead="Illustrative examples of the asset categories inside the world. Real listings, prices and ownership history live in the marketplace once you are a citizen." />
        <div className="mt-12 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {SHOWCASE_ASSETS.slice(0, 4).map((asset) => (
            <AssetShowcaseCard key={asset.name} asset={asset} />
          ))}
        </div>
        <Reveal className="mt-12">
          <PrimaryCta testId="properties-cta-become">Start your portfolio</PrimaryCta>
        </Reveal>
      </Section>

      <ClosingCta headline="Somebody will own the best address in this world."
        subline="It may as well be you."
        supporting="Residences, land, towers, vehicles and landmarks — all inside Alexanders.life." />
      <Section className="!py-0 pb-16">
        <DisclaimerNote>
          Assets shown are illustrative representations of in-world categories. All ownership exists
          inside the digital Alexander world and represents no real-world property, asset or title.
          {" "}{ALEX_DISCLAIMER}
        </DisclaimerNote>
      </Section>
    </PublicShell>
  );
}
