import React, { useState } from "react";
import { ChevronDown } from "lucide-react";
import { PublicShell } from "@/components/marketing/PublicShell";
import {
  ClosingCta, DisclaimerNote, Section, SectionIntro,
} from "@/components/marketing/MarketingUI";
import { Reveal } from "@/components/marketing/Motion";
import { ALEX_DISCLAIMER, FAQS, MARKETING_IMAGES } from "@/constants/marketing";
import { cn } from "@/lib/utils";

export default function Faq() {
  const [open, setOpen] = useState(0);

  return (
    <PublicShell seo={{
      title: "Alexanders.life FAQ — Dating, Friendship, Safety & Privacy",
      description:
        "Answers about Alexanders.life: how Discover and dating work, friendship, 18+ rules, location privacy, blocking, reporting, Experiences and your Alexander identity.",
      image: MARKETING_IMAGES.heroCity,
      path: "/faq",
      structuredData: {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        mainEntity: FAQS.map((item) => ({
          "@type": "Question",
          name: item.q,
          acceptedAnswer: { "@type": "Answer", text: item.a },
        })),
      },
    }}>
      <Section className="pt-14">
        <SectionIntro level={1} eyebrow="FAQ" title="Questions worth asking."
          lead="Everything a new citizen usually wants to know before stepping through the gates." />

        <div className="mt-12 max-w-3xl" data-testid="faq-list">
          {FAQS.map((item, index) => {
            const isOpen = open === index;
            return (
              <Reveal key={item.q} delay={index * 30}>
                <div className="border-b border-gold/20">
                  <button type="button" onClick={() => setOpen(isOpen ? -1 : index)}
                    aria-expanded={isOpen} data-testid={`faq-question-${index}`}
                    className="flex w-full items-center justify-between gap-6 py-5 text-left">
                    <span className="display text-base text-slate-100 sm:text-lg">{item.q}</span>
                    <ChevronDown className={cn(
                      "h-4 w-4 shrink-0 text-gold-deep transition-transform duration-300 motion-reduce:transition-none",
                      isOpen && "rotate-180",
                    )} />
                  </button>
                  <div className={cn(
                    "grid overflow-hidden transition-all duration-300 motion-reduce:transition-none",
                    isOpen ? "grid-rows-[1fr] pb-5 opacity-100" : "grid-rows-[0fr] opacity-0",
                  )}>
                    <p className="min-h-0 max-w-2xl text-sm leading-relaxed text-slate-400">{item.a}</p>
                  </div>
                </div>
              </Reveal>
            );
          })}
        </div>
      </Section>

      <ClosingCta />
      <Section className="!py-0 pb-16"><DisclaimerNote>{ALEX_DISCLAIMER}</DisclaimerNote></Section>
    </PublicShell>
  );
}
