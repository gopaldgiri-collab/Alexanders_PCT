import React, { useEffect, useMemo, useState } from "react";
import { Link, Navigate, useParams } from "react-router-dom";
import { CalendarDays, Compass, Handshake, Heart, MapPin, Plane, Share2, ShieldCheck, Sparkles, Target, Users } from "lucide-react";
import { toast } from "sonner";
import { PublicShell } from "@/components/marketing/PublicShell";
import { ClosingCta, LuxCard, PrimaryCta, SecondaryCta, Section, SectionIntro, Shot } from "@/components/marketing/MarketingUI";
import { Reveal } from "@/components/marketing/Motion";
import { FAQS, SEO_CITIES, SEO_INTERESTS } from "@/constants/marketing";
import { ACCENT, CITY_IMAGES, EXPERIENCE_EMOJI, PEOPLE_IMAGES } from "@/constants/people";
import { useAuth } from "@/context/AuthContext";
import { api } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import { cn } from "@/lib/utils";
import { SITE_URL } from "@/lib/seo";
import { ShareButtons } from "@/components/people/InviteCard";

const BACKEND = process.env.REACT_APP_BACKEND_URL;
const faqSubset = (qs) => FAQS.filter((f) => qs.includes(f.q));
const faqLd = (items) => ({ "@context": "https://schema.org", "@type": "FAQPage",
  mainEntity: items.map((f) => ({ "@type": "Question", name: f.q, acceptedAnswer: { "@type": "Answer", text: f.a } })) });

function share(url, title) {
  if (navigator.share) navigator.share({ title, url }).catch(() => {});
  else navigator.clipboard?.writeText(url).then(() => toast.success("Link copied."), () => toast.message(url));
}

/* ------------------------------ Shared blocks ------------------------------ */

const L = {
  meet: ["Meet people", "/meet-people"], discover: ["Discover people", "/discover"], dating: ["Dating", "/dating"],
  friendship: ["Friendship", "/friendship"], friends: ["Make friends", "/make-friends"], experiences: ["Experiences", "/experiences"],
  world: ["Explore the world", "/world"], life: ["Your digital life", "/life"], activity: ["Activity partners", "/activity-partners"],
  travel: ["Travel friends", "/travel-friends"], social: ["Social discovery", "/social-discovery"], safety: ["Safety & privacy FAQ", "/faq"],
  how: ["How it works", "/how-it-works"], pune: ["People in Pune", "/people/pune"], mumbai: ["People in Mumbai", "/people/mumbai"],
  dubai: ["People in Dubai", "/people/dubai"], london: ["People in London", "/people/london"],
  dmumbai: ["Dating in Mumbai", "/dating/mumbai"], dpune: ["Dating in Pune", "/dating/pune"], ddubai: ["Dating in Dubai", "/dating/dubai"], dlondon: ["Dating in London", "/dating/london"],
};
/** Product hierarchy for people and search engines: where to go next from each page. */
export const RELATED = {
  "/": ["meet", "discover", "dating", "friendship", "experiences", "world"],
  "/discover": ["meet", "dating", "friendship", "experiences", "mumbai", "pune"],
  "/dating": ["meet", "experiences", "dmumbai", "dpune", "ddubai", "dlondon", "safety"],
  "/friendship": ["discover", "activity", "experiences", "friends", "pune", "london"],
  "/experiences": ["discover", "world", "activity", "travel", "friendship"],
  "/world": ["experiences", "travel", "life", "discover"],
  "/life": ["world", "experiences", "how", "discover"],
  "/meet-people": ["discover", "dating", "friendship", "experiences", "world"],
  "/make-friends": ["friendship", "activity", "experiences", "mumbai", "dubai"],
  "/travel-friends": ["world", "experiences", "friendship", "dubai", "london"],
  "/activity-partners": ["friendship", "experiences", "discover", "pune", "mumbai"],
  "/social-discovery": ["discover", "dating", "friendship", "experiences", "world", "life"],
};
export const RelatedLinks = ({ from, className, testId = "related-links" }) => {
  const keys = RELATED[from] || (from?.startsWith("/dating/") ? ["dating", "meet", "experiences", "safety"] : from?.startsWith("/people/") ? ["meet", "friendship", "dating", "experiences"] : null);
  if (!keys) return null;
  return (
    <nav aria-label="Continue exploring" className={cn("flex flex-wrap items-center gap-2", className)} data-testid={testId}>
      <span className="mr-1 text-[12px] font-semibold uppercase tracking-[0.16em] text-slate-500">Continue exploring</span>
      {keys.map((k) => <Link key={k} to={L[k][1]} className="rounded-full border border-gold/30 bg-surface px-4 py-2 text-[13px] font-medium text-slate-200 hover:border-gold">{L[k][0]} →</Link>)}
    </nav>
  );
};

export const ExploreLinks = ({ title = "Explore Alexanders.life", testId = "explore-links", from }) => (
  <Section tone="tint">
    {from && <RelatedLinks from={from} className="mb-10" />}
    <SectionIntro eyebrow="Explore" title={title} />
    <div className="mt-8 grid gap-8 md:grid-cols-3" data-testid={testId}>
      <div>
        <p className="eyebrow mb-3">Cities</p>
        <ul className="space-y-2 text-sm">{SEO_CITIES.map((c) => (
          <li key={c.slug}><Link className="text-slate-300 hover:text-gold-deep" to={`/people/${c.slug}`}>People & experiences in {c.name}</Link> · <Link className="text-slate-500 hover:text-gold-deep" to={`/dating/${c.slug}`}>Dating</Link></li>
        ))}</ul>
      </div>
      <div>
        <p className="eyebrow mb-3">Interests</p>
        <div className="flex flex-wrap gap-2">{SEO_INTERESTS.map((i) => (
          <Link key={i.slug} to={`/interests/${i.slug}`} className="rounded-full border border-gold/25 bg-surface px-3 py-1.5 text-[13px] text-slate-300 hover:border-gold">{i.name}</Link>
        ))}</div>
      </div>
      <div>
        <p className="eyebrow mb-3">Ways to meet</p>
        <ul className="space-y-2 text-sm">{[["Meet people", "/meet-people"], ["Dating", "/dating"], ["Make friends", "/make-friends"], ["Travel friends", "/travel-friends"], ["Activity partners", "/activity-partners"], ["Experiences", "/experiences"], ["Social discovery", "/social-discovery"], ["FAQ", "/faq"]].map(([l, p]) => (
          <li key={p}><Link to={p} className="text-slate-300 hover:text-gold-deep">{l}</Link></li>
        ))}</ul>
      </div>
    </div>
  </Section>
);

const FaqBlock = ({ items }) => items.length > 0 && (
  <Section>
    <SectionIntro eyebrow="FAQ" title="Good to know" />
    <dl className="mt-8 max-w-3xl divide-y divide-gold/20" data-testid="seo-faq">
      {items.map((f) => (
        <div key={f.q} className="py-5"><dt className="display text-base text-slate-100">{f.q}</dt><dd className="mt-2 text-sm leading-relaxed text-slate-400">{f.a}</dd></div>
      ))}
    </dl>
  </Section>
);

/* ------------------------------ Use-case landings ------------------------------ */

const LANDINGS = {
  "meet-people": {
    accent: ACCENT.discover, icon: Compass, image: PEOPLE_IMAGES.friendsTable,
    seo: { title: "Meet People Near You & Around the World — Alexanders.life", description: "Meet new people through shared interests, cities and experiences. Friendship, dating, travel and activity partners — on one social discovery platform." },
    eyebrow: "Meet people", h1: "Meet people who share your world.",
    lead: "Alexanders.life helps you meet interesting people through the things you actually love — books, films, cricket, coffee, travel — and the cities you live in or dream of.",
    points: [["Interests first", "Pick from books, movies, music, sports, travel, food and lifestyle — then see who shares them."], ["Your city, or anywhere", "Discover people in your city, nearby, in your country or anywhere in the world."], ["Say hello with context", "Every profile shows what you have in common and suggests a conversation starter."], ["Do something together", "Turn a connection into coffee, a match, a walk or a trip."]],
    faqs: ["What is Alexanders.life?", "How does Discover work?", "Is Alexanders.life free to join?", "Can I choose my location?"],
  },
  "make-friends": {
    accent: ACCENT.connect, icon: Handshake, image: PEOPLE_IMAGES.friends,
    seo: { title: "Make Friends Online & In Your City — Alexanders.life", description: "Find friends who share your interests. No dating required — meet friends, hobby partners and people to explore your city with." },
    eyebrow: "Make friends", h1: "New friends, no swiping required.",
    lead: "Moved to a new city? Want people for weekend plans, book clubs or morning runs? Choose Friendship and meet people who are looking for the same thing.",
    points: [["Friendship is first-class", "Connect mode is built for friends — no dating profile needed."], ["Common ground, shown", "See the things you share — interests, places, answers — before you say hi."], ["Group experiences", "Join a coffee meetup or a game night with a small group."], ["Safe by default", "Control who can message you; block or report anyone, anytime."]],
    faqs: ["Can I use Alexanders.life for friendship?", "What are Experiences?", "How do I block someone?", "Is Alexanders.life 18+?"],
  },
  "travel-friends": {
    accent: ACCENT.discover, icon: Plane, image: PEOPLE_IMAGES.sunsetDate,
    seo: { title: "Find Travel Friends & Travel Partners — Alexanders.life", description: "Meet travel partners, locals and people who have been where you want to go. Share tips, plan trips and explore cities together." },
    eyebrow: "Travel friends", h1: "Find people to explore the world with.",
    lead: "Add the places you've been and the places you want to go. Alexanders.life shows travel partners, locals in your destination and people who've already been there.",
    points: [["Travel partners", "People who chose \"Travel partners\" as what they're looking for."], ["Been there, can help", "Meet people who have visited the places on your list."], ["Locals in your destination", "Choose a destination city and meet people who live there."], ["Plan a trip together", "Create a travel experience and invite your connections."]],
    faqs: ["Can I choose my location?", "Can I hide my location?", "What are Experiences?"],
  },
  "activity-partners": {
    accent: ACCENT.connect, icon: Target, image: PEOPLE_IMAGES.cafe,
    seo: { title: "Find Activity, Sports & Hobby Partners — Alexanders.life", description: "Meet sports partners, running buddies, gaming, study, creative and event partners near you." },
    eyebrow: "Activity partners", h1: "Someone to play, learn and create with.",
    lead: "Cricket on Sunday, a badminton doubles partner, a study buddy, a gig companion or a co-creator — say what you want and find people who want it too.",
    points: [["Sports partners", "Cricket, football, tennis, badminton, running, gym and more."], ["Study & creative partners", "Learn a language, prepare for exams, make music or art."], ["Gaming & events", "Squad up online or find company for concerts and festivals."], ["Near you", "Nearby, same city or a city you choose — always approximate."]],
    faqs: ["Can I use Alexanders.life for friendship?", "Can I choose my location?", "What are Experiences?"],
  },
  "social-discovery": {
    accent: ACCENT.gold, icon: Sparkles, image: PEOPLE_IMAGES.dinner,
    seo: { title: "Social Discovery Platform — Meet, Connect, Date & Live | Alexanders.life", description: "Alexanders.life is a social discovery platform for meeting people, making friends, dating, discovering experiences and exploring a digital world together." },
    eyebrow: "Social discovery", h1: "Social discovery, not just another feed.",
    lead: "People, cities, interests and experiences — discovered together. Alexanders.life is a place to meet people, make friends, date and build a shared digital life.",
    points: [["Meet", "Discover people through what you love and where you are."], ["Connect", "Friends, travel, sports, study, creative and event partners."], ["Date", "Opt-in, 18+ and intentional — never an endless swipe."], ["Live", "Travel between cities, find a home, work and build together in a digital world."]],
    faqs: ["What is Alexanders.life?", "Is Alexanders.life a dating app?", "What is an Alexander identity?", "Are the demo members real people?"],
  },
};

export function SeoLanding({ page }) {
  const c = LANDINGS[page];
  const faqs = useMemo(() => faqSubset(c.faqs), [c]);
  const seo = useMemo(() => ({ ...c.seo, path: `/${page}`, image: c.image, structuredData: faqLd(faqs) }), [c, page, faqs]);
  const Icon = c.icon;
  return (
    <PublicShell seo={seo}>
      <section className="px-4 pb-12 pt-8 sm:px-6 lg:px-12 lg:pb-16 lg:pt-16">
        <div className="mx-auto grid max-w-7xl items-center gap-10 lg:grid-cols-2">
          <Reveal>
            <p className={cn("eyebrow inline-flex items-center gap-2", c.accent.text)} data-testid={`seo-${page}-eyebrow`}><Icon className="h-4 w-4" />{c.eyebrow}</p>
            <h1 data-testid={`seo-${page}-title`} className="display mt-4 text-4xl leading-[1.03] text-slate-100 sm:text-6xl">{c.h1}</h1>
            <p className="mt-5 max-w-xl text-base leading-relaxed text-slate-400 sm:text-lg">{c.lead}</p>
            <div className="mt-8 flex flex-wrap gap-3"><PrimaryCta testId={`seo-${page}-join`}>Join free</PrimaryCta><SecondaryCta to="/faq" testId={`seo-${page}-faq`}>How it works</SecondaryCta></div>
            <p className="mt-4 text-[12px] text-slate-500">18+ · Free to join · Your private details stay private</p>
          </Reveal>
          <Reveal delay={120}><Shot src={c.image} alt={c.h1} ratio="aspect-[4/3]" priority className="rounded-3xl" /></Reveal>
        </div>
      </section>
      <Section tone="tint">
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {c.points.map(([t, copy], i) => (
            <Reveal key={t} delay={i * 60}><LuxCard className={cn("h-full rounded-3xl", c.accent.border)}><span className={cn("mb-4 block h-1 w-8 rounded-full", c.accent.bar)} /><h2 className="text-base font-semibold text-slate-100">{t}</h2><p className="mt-2 text-sm leading-relaxed text-slate-400">{copy}</p></LuxCard></Reveal>
          ))}
        </div>
      </Section>
      <FaqBlock items={faqs} />
      <ExploreLinks from={`/${page}`} />
      <ClosingCta />
    </PublicShell>
  );
}

/* ------------------------------ City hubs ------------------------------ */

const CITY_COPY = {
  pune: { line: "Cafés in Koregaon Park, treks to Sinhagad and a city full of students, startups and music.", ideas: ["Morning trek & breakfast", "Café hopping", "Weekend cricket", "Startup meetups"] },
  mumbai: { line: "Sea-face sunsets, street food, late dinners and cricket on every maidan.", ideas: ["Marine Drive walk", "Street-food trail", "Gallery evening", "Sunday cricket"] },
  dubai: { line: "Sky-high coffee, desert drives, beach mornings and a city of people from everywhere.", ideas: ["Desert drive", "Beach brunch", "Salsa night", "Marina run"] },
  london: { line: "Galleries, gigs, park runs, supper clubs and long walks along the river.", ideas: ["Gallery afternoon", "Park run", "Jazz night", "Supper club"] },
};
const HUB_SECTIONS = [
  { key: "people", icon: Users, title: "People", copy: "Meet people who live in or love the city." },
  { key: "dating", icon: Heart, title: "Dating", copy: "Opt-in, 18+ dating with people nearby." },
  { key: "friends", icon: Handshake, title: "Friends", copy: "Friendship, no dating required." },
  { key: "activities", icon: Target, title: "Activities", copy: "Sports, study, creative and event partners." },
];

export function CityHub({ dating = false }) {
  const { city } = useParams();
  const slug = (city || "").toLowerCase();
  const [data, setData] = useState(null);
  const [missing, setMissing] = useState(false);
  useEffect(() => {
    setData(null); setMissing(false);
    api.get(`/public/city/${slug}`).then(({ data: d }) => setData(d)).catch(() => setMissing(true));
  }, [slug]);
  const name = data?.name || SEO_CITIES.find((c) => c.slug === slug)?.name || "";
  const copy = CITY_COPY[slug] || {};
  const seo = useMemo(() => ({
    title: dating ? `Dating in ${name} — Meet Someone Special | Alexanders.life` : `People & Experiences in ${name} — Meet, Make Friends, Date | Alexanders.life`,
    description: dating ? `Intentional, 18+ dating in ${name}. Meet people through shared interests, conversations and experiences — never an endless swipe.`
      : `Meet people in ${name}: friends, dating, travel and activity partners, and experiences. ${copy.line || ""}`,
    path: `/${dating ? "dating" : "people"}/${slug}`, image: CITY_IMAGES[data?.world_code] || PEOPLE_IMAGES.friends,
    structuredData: { "@context": "https://schema.org", "@type": "BreadcrumbList", itemListElement: [
      { "@type": "ListItem", position: 1, name: "Alexanders.life", item: `${SITE_URL}/` },
      { "@type": "ListItem", position: 2, name: dating ? "Dating" : "People", item: `${SITE_URL}/${dating ? "dating" : "meet-people"}` },
      { "@type": "ListItem", position: 3, name, item: `${SITE_URL}/${dating ? "dating" : "people"}/${slug}` }] },
  }), [dating, name, slug, copy.line, data?.world_code]);
  if (missing) return <Navigate to="/meet-people" replace />;
  return (
    <PublicShell seo={seo}>
      <section className="px-4 pt-6 sm:px-6 lg:px-12 lg:pt-12">
        <div className="relative mx-auto max-w-7xl overflow-hidden rounded-[2rem]">
          <img src={CITY_IMAGES[data?.world_code] || PEOPLE_IMAGES.friends} alt={name} className="absolute inset-0 h-full w-full object-cover" />
          <div className="absolute inset-0 bg-gradient-to-r from-[rgba(20,14,4,0.85)] via-[rgba(20,14,4,0.55)] to-[rgba(20,14,4,0.2)]" />
          <div className="relative max-w-2xl p-7 text-[#ffffff] sm:p-14">
            <p className="text-[11px] font-semibold uppercase tracking-[0.26em] text-[#e7d6a8]">{data?.region ? `${data.region}, ` : ""}{data?.country}</p>
            <h1 data-testid="city-hub-title" className="display mt-3 text-4xl sm:text-6xl">{dating ? `Dating in ${name}` : `People & Experiences in ${name}`}</h1>
            <p className="mt-4 text-[15px] opacity-90 sm:text-lg">{copy.line}</p>
            <div className="mt-6 flex flex-wrap gap-3">
              <PrimaryCta testId="city-hub-join">Join free</PrimaryCta>
            </div>
            <div className="mt-4 max-w-md" data-testid="city-hub-share">
              <ShareButtons url={`${typeof window !== "undefined" ? window.location.origin : SITE_URL}/api/public/share/city/${slug}`}
                title={`People & Experiences in ${name} — Alexanders.life`} text={`People & Experiences in ${name} on Alexanders.life`} testId="city-share" />
            </div>
            {data && <p className="mt-5 text-[12px] opacity-80" data-testid="city-hub-members">{dating ? data.dating_members.label : data.members.label} in {name}</p>}
          </div>
        </div>
      </section>
      <Section>
        <div className="grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4" data-testid="city-hub-sections">
          {HUB_SECTIONS.map(({ key, icon: Icon, title, copy: c }) => (
            <LuxCard key={key} className={cn("rounded-3xl", key === "dating" && dating && "border-date/50")}>
              <Icon className={cn("h-5 w-5", key === "dating" ? "text-date-deep" : key === "people" ? "text-discover-deep" : "text-connect-deep")} />
              <h2 className="mt-3 text-base font-semibold text-slate-100">{title} in {name}</h2><p className="mt-1 text-sm text-slate-400">{c}</p>
            </LuxCard>
          ))}
        </div>
      </Section>
      {dating && (
        <Section tone="tint">
          <SectionIntro eyebrow="How dating works" title={`Intentional dating in ${name}`} lead="Turn on your dating profile (18+ only), say what you're looking for, and show interest in people who fit. When it's mutual, start a conversation — then plan a first date experience." />
          <div className="mt-6 flex flex-wrap gap-2">{["Opt-in & 18+", "Only visible to other daters", "Mutual interest opens chat", "Block & report anywhere"].map((t) => <span key={t} className="rounded-full bg-date-pale px-3 py-1.5 text-[13px] text-date-deep">{t}</span>)}</div>
        </Section>
      )}
      <Section tone={dating ? "plain" : "tint"}>
        <SectionIntro eyebrow="Experiences" title={`Things to do together in ${name}`} />
        {data?.experiences?.length ? (
          <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3" data-testid="city-hub-experiences">
            {data.experiences.map((e) => <PublicExperienceCard key={e.experience_id} e={e} />)}
          </div>
        ) : (
          <div className="mt-8 flex flex-wrap gap-3" data-testid="city-hub-ideas">
            {(copy.ideas || []).map((i) => <span key={i} className="rounded-2xl border border-gold/25 bg-surface px-4 py-3 text-sm text-slate-300">✨ {i}</span>)}
            <p className="w-full text-[12px] text-slate-500">Ideas to get started — members create and join real experiences inside the app.</p>
          </div>
        )}
      </Section>
      {(data?.places?.length > 0 || data?.popular_interests?.length > 0) && (
        <Section>
          {data.places?.length > 0 && <><p className="eyebrow mb-3">Places in {name}</p><div className="flex flex-wrap gap-2">{data.places.map((p) => <span key={p.name} className="inline-flex items-center gap-1 rounded-full bg-surface px-3 py-1.5 text-[13px] text-slate-300"><MapPin className="h-3.5 w-3.5 text-gold-deep" />{p.name}</span>)}</div></>}
          {data.popular_interests?.length > 0 && <><p className="eyebrow mb-3 mt-8">Popular interests</p><div className="flex flex-wrap gap-2">{data.popular_interests.map((i) => <span key={i.interest} className="rounded-full bg-gold/[0.12] px-3 py-1.5 text-[13px] text-gold-deep">{i.interest}</span>)}</div></>}
        </Section>
      )}
      <Section className="!py-6"><p className="flex items-center gap-2 text-[12px] text-slate-500"><ShieldCheck className="h-4 w-4 text-gold-deep" />{data?.privacy_note || "Only community-level information is shown."}</p></Section>
      <ExploreLinks from={`/${dating ? "dating" : "people"}/${slug}`} />
      <ClosingCta />
    </PublicShell>
  );
}

/* ------------------------------ Interest hubs ------------------------------ */

export function InterestHub() {
  const { slug } = useParams();
  const [data, setData] = useState(null);
  const [missing, setMissing] = useState(false);
  useEffect(() => {
    setData(null); setMissing(false);
    api.get(`/public/interest/${slug}`).then(({ data: d }) => setData(d)).catch(() => setMissing(true));
  }, [slug]);
  const name = data?.name || SEO_INTERESTS.find((i) => i.slug === slug)?.name || "";
  const seo = useMemo(() => ({
    title: `${name} Lovers on Alexanders.life — Meet People Who Love ${name}`,
    description: `Meet people who love ${name.toLowerCase()} — friends, activity partners, dates and experiences, near you or anywhere.`,
    path: `/interests/${slug}`, image: PEOPLE_IMAGES.friendsTable,
  }), [name, slug]);
  if (missing) return <Navigate to="/meet-people" replace />;
  return (
    <PublicShell seo={seo}>
      <Section className="pt-10">
        <p className="eyebrow">{data?.category || "Interest"}</p>
        <h1 data-testid="interest-hub-title" className="display mt-3 text-4xl text-slate-100 sm:text-6xl">{name} lovers on Alexanders.life</h1>
        <p className="mt-4 max-w-2xl text-lg text-slate-400">Find people who love {name.toLowerCase()} as much as you do — for friendship, activities, travel, dating or simply a great conversation.</p>
        <div className="mt-7 flex flex-wrap gap-3">
          <PrimaryCta testId="interest-hub-join">Join free</PrimaryCta>
          <button type="button" onClick={() => share(`${BACKEND}/api/public/share/interest/${slug}`, `${name} Lovers on Alexanders.life`)} data-testid="interest-hub-share"
            className="inline-flex items-center gap-2 rounded-full border border-gold/40 px-5 py-3 text-sm font-semibold text-gold-deep"><Share2 className="h-4 w-4" /> Share</button>
        </div>
        {data && <p className="mt-4 text-[12px] text-slate-500">{data.members.label} · shown as a community total only</p>}
      </Section>
      {data?.related?.length > 0 && (
        <Section tone="tint">
          <SectionIntro eyebrow="Related interests" title={`If you love ${name.toLowerCase()}…`} />
          <div className="mt-6 flex flex-wrap gap-2">{data.related.map((r) => <span key={r} className="rounded-full border border-gold/25 bg-surface px-3 py-1.5 text-[13px] text-slate-300">{r}</span>)}</div>
          <p className="mt-4 text-sm text-slate-400">When you both pick {name.toLowerCase()}, profiles show it under “things you have in common” — with a conversation starter to break the ice.</p>
        </Section>
      )}
      {data?.experiences?.length > 0 && (
        <Section>
          <SectionIntro eyebrow="Experiences" title={`${name} experiences`} />
          <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{data.experiences.map((e) => <PublicExperienceCard key={e.experience_id} e={e} />)}</div>
        </Section>
      )}
      <Section>
        <p className="eyebrow mb-3">{name} by city</p>
        <div className="flex flex-wrap gap-2">{SEO_CITIES.map((c) => <Link key={c.slug} to={`/people/${c.slug}`} className="rounded-full bg-surface px-4 py-2 text-sm text-slate-300 hover:text-gold-deep">{name} fans in {c.name}</Link>)}</div>
      </Section>
      <ExploreLinks />
      <ClosingCta />
    </PublicShell>
  );
}

/* ------------------------------ Public experience ------------------------------ */

const PublicExperienceCard = ({ e }) => (
  <Link to={`/e/${e.experience_id}`} className="block rounded-3xl border border-gold/20 bg-surface p-5 transition hover:border-gold/50" data-testid={`public-experience-${e.experience_id}`}>
    <p className="text-2xl">{EXPERIENCE_EMOJI[e.category] || "✨"}</p>
    <p className="mt-2 text-base font-semibold text-slate-100">{e.title}</p>
    <p className="mt-1 text-[13px] text-slate-500">{[e.category_label, e.city, e.starts_at && formatDateTime(e.starts_at)].filter(Boolean).join(" · ")}</p>
  </Link>
);

export function PublicExperience() {
  const { experienceId } = useParams();
  const { session } = useAuth();
  const [e, setE] = useState(null);
  const [missing, setMissing] = useState(false);
  useEffect(() => { api.get(`/public/experience/${experienceId}`).then(({ data }) => setE(data)).catch(() => setMissing(true)); }, [experienceId]);
  const seo = useMemo(() => e ? ({
    title: `${e.title}${e.city ? ` — ${e.city}` : ""} | Alexanders.life`,
    description: `${e.category_label || "Experience"}${e.starts_at ? ` on ${formatDateTime(e.starts_at)}` : ""}. Meet people and do something together on Alexanders.life.`,
    path: `/e/${experienceId}`, image: PEOPLE_IMAGES.cafe,
    structuredData: { "@context": "https://schema.org", "@type": "Event", name: e.title, startDate: e.starts_at || undefined,
      eventAttendanceMode: "https://schema.org/MixedEventAttendanceMode", location: { "@type": "Place", name: [e.place, e.city].filter(Boolean).join(", ") || "Alexanders.life" },
      organizer: { "@type": "Organization", name: "Alexanders.life" }, description: e.description || undefined },
  }) : { title: "Experience — Alexanders.life", path: `/e/${experienceId}`, robots: "noindex" }, [e, experienceId]);
  if (session) return <Navigate to={`/experiences/${experienceId}`} replace />;
  return (
    <PublicShell seo={seo}>
      <Section className="pt-10">
        {missing ? (
          <div className="rounded-3xl bg-surface p-10 text-center" data-testid="public-experience-missing"><p className="text-lg font-semibold text-slate-100">This experience isn't public</p><p className="mt-1 text-sm text-slate-500">It may be private, finished or cancelled.</p><div className="mt-5"><PrimaryCta>Join Alexanders</PrimaryCta></div></div>
        ) : !e ? <p className="text-slate-500">Loading…</p> : (
          <div className="mx-auto max-w-3xl rounded-[2rem] border border-gold/20 bg-surface p-7 sm:p-10" data-testid="public-experience">
            <p className="text-4xl">{EXPERIENCE_EMOJI[e.category] || "✨"}</p>
            <p className="eyebrow mt-4">{e.category_label}</p>
            <h1 className="display mt-2 text-3xl text-slate-100 sm:text-5xl">{e.title}</h1>
            <div className="mt-4 flex flex-wrap gap-x-5 gap-y-1 text-sm text-slate-400">
              {(e.place || e.city) && <span className="flex items-center gap-1"><MapPin className="h-4 w-4" />{[e.place, e.city].filter(Boolean).join(", ")}</span>}
              {e.starts_at && <span className="flex items-center gap-1"><CalendarDays className="h-4 w-4" />{formatDateTime(e.starts_at)}</span>}
              <span className="flex items-center gap-1"><Users className="h-4 w-4" />{e.participant_count}/{e.capacity} going</span>
            </div>
            {e.host?.alexander_id && <p className="mt-3 text-sm text-slate-400" data-testid="public-experience-host">Hosted by <span className="font-semibold text-slate-200">{e.host.alexander_id}</span></p>}
            {e.description && <p className="mt-5 whitespace-pre-line leading-relaxed text-slate-300">{e.description}</p>}
            <div className="mt-7 flex flex-wrap gap-3">
              <PrimaryCta testId="public-experience-join">Join to take part</PrimaryCta>
            </div>
            <div className="mt-4" data-testid="public-experience-share">
              <ShareButtons url={`${window.location.origin}/api/public/share/experience/${experienceId}`} title={e.title}
                text={`${e.title} — join me on Alexanders.life`} testId="public-experience-share" />
            </div>
            <p className="mt-5 text-[12px] text-slate-500">Who's going is only visible to members. Alexanders.life is 18+.</p>
          </div>
        )}
      </Section>
      <ExploreLinks />
    </PublicShell>
  );
}
