import React from "react";
import { Link } from "react-router-dom";
import { PublicShell } from "@/components/marketing/PublicShell";
import { DisclaimerNote, Section, SectionIntro } from "@/components/marketing/MarketingUI";
import { Reveal } from "@/components/marketing/Motion";
import { ALEX_DISCLAIMER, MARKETING_IMAGES } from "@/constants/marketing";

/**
 * Legal placeholders.
 *
 * No legal text is invented here. Each page states plainly that the final
 * document has not been published yet, except the digital economy disclaimer,
 * which repeats only the factual product statements used across the product.
 */
const PAGES = {
  terms: {
    eyebrow: "Legal",
    title: "Terms of Service",
    lead: "Placeholder. The final Terms of Service for Alexanders.life have not been published yet.",
    body: [
      "This page exists so the route is in place. It is not a contract, it is not a summary of one, and nothing on it should be relied upon.",
      "When the Terms are published they will cover account eligibility, acceptable behaviour inside the world, prohibited content and activity, moderation and suspension, and how the in-world economy may be used.",
    ],
  },
  privacy: {
    eyebrow: "Legal",
    title: "Privacy Policy",
    lead: "Placeholder. The final Privacy Policy for Alexanders.life has not been published yet.",
    body: [
      "This page exists so the route is in place. It does not describe current data practices and should not be relied upon.",
      "What is true of the product today: every citizen plays under a generated Alexander identity, your real name is not required for normal play, and citizens control their own profile visibility, discoverability and blocking inside the world.",
    ],
  },
  disclaimer: {
    eyebrow: "Legal",
    title: "Digital Economy Disclaimer",
    lead: "Alexanders.life is a digital-life game. Everything inside it is fictional.",
    body: [
      "ALEX is a digital in-world currency used inside Alexanders.life. It does not represent real-world currency, securities or ownership of real-world assets.",
      "All properties, land, buildings, vehicles, landmarks, digital objects, products and companies exist only inside the Alexander world. They confer no real-world title, equity, share or legal interest.",
      "There are no deposits, no withdrawals, no cryptocurrency, no tokens, no real-money trading and no gambling. ALEX cannot be exchanged for real money and is not an investment.",
      "Ownership percentages in Alexander companies are fictional game mechanics. They are not securities and pay no dividends.",
      "Nothing in Alexanders.life is financial advice or a financial product.",
    ],
  },
};

export default function LegalPage({ page = "terms" }) {
  const content = PAGES[page] || PAGES.terms;
  const isDisclaimer = page === "disclaimer";

  return (
    <PublicShell seo={{
      title: `${content.title} — Alexanders.life`,
      description: content.lead,
      image: MARKETING_IMAGES.heroCity,
      path: page === "disclaimer" ? "/digital-economy-disclaimer" : `/${page}`,
    }}>
      <Section className="pt-14">
        <SectionIntro eyebrow={content.eyebrow} title={content.title} lead={content.lead} />
        {!isDisclaimer && (
          <Reveal delay={80} className="mt-8">
            <p className="mono inline-flex rounded-full border border-gold/35 bg-gold/[0.07] px-4 py-2 text-[10px] font-semibold uppercase tracking-[0.18em] text-gold-deep">
              Placeholder · not a final legal document
            </p>
          </Reveal>
        )}
        <Reveal delay={140} className="mt-10 max-w-3xl space-y-5">
          {content.body.map((paragraph) => (
            <p key={paragraph} className="text-sm leading-relaxed text-slate-400">{paragraph}</p>
          ))}
        </Reveal>
        <Reveal className="mt-12 flex flex-wrap gap-5">
          <Link to="/faq" className="mono text-[11px] font-semibold uppercase tracking-[0.16em] text-gold-deep hover:text-gold-muted">
            Read the FAQ →
          </Link>
          <Link to="/economy" className="mono text-[11px] font-semibold uppercase tracking-[0.16em] text-gold-deep hover:text-gold-muted">
            How the economy works →
          </Link>
        </Reveal>
      </Section>
      <Section className="!py-0 pb-16"><DisclaimerNote>{ALEX_DISCLAIMER}</DisclaimerNote></Section>
    </PublicShell>
  );
}
