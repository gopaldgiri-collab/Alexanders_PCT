import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowUpRight, Briefcase, Compass, Home, MapPin, Sparkles, Users } from "lucide-react";
import { Panel } from "@/components/alexander/Panel";
import { CitizenRow } from "@/components/alexander/CitizenCard";
import { InlineLoader } from "@/components/alexander/States";
import {
  ChallengeCard, GoldButton, QuietButton, SectionHeading, SkillProgress, StatTile,
} from "@/components/alexander/WorkCards";
import { api, apiMessage } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { formatAlex, formatAlexCompact, formatRelative } from "@/lib/format";
import { toast } from "sonner";

function greeting() {
  const hour = new Date().getHours();
  if (hour < 12) return "Good morning";
  if (hour < 18) return "Good afternoon";
  return "Good evening";
}

/**
 * The Alexander Digital Life Command Center.
 * Three zones on desktop: navigation (shell) · life · signals.
 */
export default function Dashboard() {
  const { session } = useAuth();
  const [data, setData] = useState(null);
  const [activity, setActivity] = useState([]);
  const [loading, setLoading] = useState(true);
  const [claiming, setClaiming] = useState("");

  const load = useCallback(async () => {
    try {
      const { data: payload } = await api.get("/command-center");
      setData(payload);
    } catch (err) {
      toast.error(apiMessage(err));
    } finally {
      setLoading(false);
    }
    api.get("/activity", { params: { scope: "FOLLOWING", page_size: 6 } })
      .then(({ data: feed }) => setActivity(feed.items || [])).catch(() => setActivity([]));
  }, []);

  useEffect(() => { load(); }, [load]);

  const claim = async (challenge) => {
    setClaiming(challenge.challenge_code);
    try {
      const { data: result } = await api.post(`/challenges/${challenge.challenge_code}/claim`);
      toast.success(`Claimed +${result.xp} XP and ${formatAlexCompact(result.alex)} ALEX.`);
      await load();
    } catch (err) {
      toast.error(apiMessage(err));
    } finally {
      setClaiming("");
    }
  };

  if (loading) return <InlineLoader label="Opening your command center…" />;

  const alexanderId = data?.identity?.alexander_id || session?.identity?.alexander_id;
  const wallet = data?.wealth?.wallet;
  const portfolio = data?.wealth?.portfolio;
  const career = data?.career || {};
  const work = data?.work || {};
  const creation = data?.creation || {};
  const business = data?.business || null;
  const world = data?.world || {};
  const society = data?.society || {};
  const challenges = (data?.challenges?.items || []).filter((c) => !c.claimed).slice(0, 2);

  return (
    <div data-testid="dashboard-page" className="grid grid-cols-1 gap-8 2xl:grid-cols-[minmax(0,1fr)_20rem]">
      {/* ---------------- Zone 2: the citizen's life ---------------- */}
      <div className="min-w-0 space-y-8">
        <section className="lux-hero relative overflow-hidden rounded-3xl p-8 sm:p-10"
          data-testid="dashboard-hero">
          <p className="eyebrow mb-3">{greeting()}, {alexanderId}</p>
          <h1 className="display max-w-xl text-3xl leading-tight text-slate-100 sm:text-4xl">
            Build your digital empire.
          </h1>
          <p className="mt-3 max-w-lg text-sm leading-relaxed text-slate-500">
            You hold {wallet ? formatAlex(wallet.total ?? wallet.balance) : "—"} ALEX
            {career.title ? ` as a ${career.title}` : ""}
            {world.city ? `, currently in ${world.city}` : ""}. What will you build today?
          </p>

          <dl className="mt-8 grid grid-cols-2 gap-6 sm:grid-cols-4">
            <div>
              <dt className="eyebrow">ALEX balance</dt>
              <dd className="mono mt-1.5 text-lg font-semibold text-gold-deep"
                data-testid="hero-balance">
                {wallet ? formatAlexCompact(wallet.available ?? wallet.balance) : "—"}
              </dd>
            </div>
            <div>
              <dt className="eyebrow">Portfolio</dt>
              <dd className="mono mt-1.5 text-lg font-semibold text-slate-100">
                {formatAlexCompact(portfolio?.estimated_current_value)}
              </dd>
            </div>
            <div>
              <dt className="eyebrow">Career level</dt>
              <dd className="mono mt-1.5 text-lg font-semibold text-slate-100">
                {career.career_level ?? 1}
              </dd>
            </div>
            <div>
              <dt className="eyebrow">Earned from work</dt>
              <dd className="mono mt-1.5 text-lg font-semibold text-slate-100">
                {formatAlexCompact(career.lifetime_earnings)}
              </dd>
            </div>
          </dl>

          <div className="mt-8 flex flex-wrap gap-3">
            <Link to="/work"><GoldButton data-testid="hero-explore-work">
              Explore work <ArrowUpRight className="h-3 w-3" />
            </GoldButton></Link>
            <Link to="/world"><QuietButton data-testid="hero-explore-world">
              Explore world
            </QuietButton></Link>
          </div>
        </section>

        <section className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          <Panel className="rounded-2xl" testId="dashboard-career-card">
            <SectionHeading eyebrow="Your career" title={career.title || "Untitled citizen"}
              action={<Link to="/skills" className="mono text-[10px] uppercase tracking-[0.16em] text-gold-light hover:text-gold-deep">All skills</Link>} />
            <div className="mb-5 rounded-xl border border-gold/20 bg-gold/[0.05] p-4">
              <div className="flex items-baseline justify-between">
                <span className="mono text-[10px] uppercase tracking-[0.16em] text-slate-500">
                  Level {career.career_level ?? 1}
                </span>
                <span className="mono text-[11px] text-gold-deep">
                  {(career.total_xp ?? 0).toLocaleString()} XP
                </span>
              </div>
              <div className="progress-track mt-2 h-1.5 overflow-hidden rounded-full">
                <div className="progress-fill h-full rounded-full"
                  style={{ width: `${Math.min(100, Math.round(((career.total_xp || 0) % 500) / 5))}%` }} />
              </div>
            </div>
            <div className="space-y-4">
              {(career.skills || []).slice(0, 4).map((skill) => (
                <SkillProgress key={skill.skill_code} skill={skill} compact />
              ))}
              {!(career.skills || []).length && (
                <p className="text-xs text-slate-500">
                  Complete work or learning to develop your first skills.
                </p>
              )}
            </div>
          </Panel>

          <Panel className="rounded-2xl" testId="dashboard-work-card">
            <SectionHeading eyebrow="Your work" title="Digital work"
              action={<Briefcase className="h-4 w-4 text-gold" aria-hidden="true" />} />
            <div className="grid grid-cols-2 gap-3">
              <StatTile label="Active" value={work.summary?.active_count ?? 0} testId="work-active" />
              <StatTile label="Applications" value={work.summary?.application_count ?? 0} />
              <StatTile label="Completed" value={work.summary?.completed_count ?? 0} />
              <StatTile label="Earned" accent
                value={`${formatAlexCompact(work.summary?.lifetime_earnings)}`} hint="ALEX" />
            </div>
            <p className="mono mt-4 text-[10px] uppercase tracking-[0.16em] text-slate-500">
              {work.open_listings ?? 0} opportunities open in Alexander
            </p>
            <Link to="/work" className="mt-4 inline-block">
              <QuietButton data-testid="dashboard-work-cta">Explore work</QuietButton>
            </Link>
          </Panel>

          <Panel className="rounded-2xl" testId="dashboard-creator-card">
            <SectionHeading eyebrow="Your creations" title="Creator economy"
              action={<Sparkles className="h-4 w-4 text-gold" aria-hidden="true" />} />
            <div className="grid grid-cols-2 gap-3">
              <StatTile label="Products" value={creation.products ?? 0} />
              <StatTile label="Published" value={creation.published ?? 0} />
              <StatTile label="Sales" value={creation.sales ?? 0} />
              <StatTile label="Creator ALEX" accent
                value={formatAlexCompact(creation.creator_earnings)} />
            </div>
            <Link to="/products" className="mt-4 inline-block">
              <QuietButton data-testid="dashboard-create-cta">Create something</QuietButton>
            </Link>
          </Panel>
        </section>

        {business && (
          <section>
            <Panel className="rounded-2xl" testId="dashboard-business-card">
              <SectionHeading eyebrow="Your enterprise" title="Digital business"
                action={(
                  <Link to="/business/mine"
                    className="mono text-[10px] uppercase tracking-[0.16em] text-gold-light">
                    My companies
                  </Link>
                )} />
              {(business.owned || []).length === 0 ? (
                <div className="rounded-xl border border-gold/20 bg-gold/[0.05] p-6 text-center">
                  <h3 className="display text-lg text-slate-100">Start Your First Empire</h3>
                  <p className="mx-auto mt-2 max-w-md text-sm text-slate-400">
                    You work, you earn and you create. Found a business and let other citizens
                    build it with you.
                  </p>
                  <Link to="/business/new" className="mt-4 inline-block">
                    <QuietButton data-testid="dashboard-business-cta">Create a business</QuietButton>
                  </Link>
                </div>
              ) : (
                <>
                  <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
                    <StatTile label="Businesses" value={business.summary?.owned_count ?? 0} />
                    <StatTile label="Treasury" accent
                      value={formatAlexCompact(business.summary?.treasury_total)} />
                    <StatTile label="Team" value={business.summary?.employees ?? 0} />
                    <StatTile label="Hiring" value={business.summary?.open_opportunities ?? 0} />
                  </div>
                  <ul className="mt-4 space-y-2">
                    {business.owned.map((company) => (
                      <li key={company.business_id}>
                        <Link to={`/business/${company.business_id}/manage`}
                          className="flex items-center justify-between gap-3 rounded-xl border border-white/[0.08] bg-white/[0.02] px-4 py-3 transition-colors hover:border-gold/30">
                          <span className="min-w-0">
                            <span className="block truncate text-sm text-slate-200">{company.name}</span>
                            <span className="mono block truncate text-[10px] uppercase tracking-[0.16em] text-slate-500">
                              L{company.level} · {company.level_label} · {company.employees} team
                            </span>
                          </span>
                          <span className="mono shrink-0 text-[11px] text-gold-deep">
                            {company.reputation}/100
                          </span>
                        </Link>
                      </li>
                    ))}
                  </ul>
                  {(business.recent_activity || []).length > 0 && (
                    <ul className="mt-4 space-y-1.5">
                      {business.recent_activity.slice(0, 3).map((event) => (
                        <li key={event.event_id} className="truncate text-xs text-slate-500">
                          {event.business_name} · {event.message}
                        </li>
                      ))}
                    </ul>
                  )}
                </>
              )}
            </Panel>
          </section>
        )}

        <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <Panel className="rounded-2xl" testId="dashboard-world-card">
            <SectionHeading eyebrow="Your world" title={world.city || "Unplaced"} />
            <ul className="space-y-3 text-sm">
              <li className="flex items-center justify-between gap-3 border-b border-white/[0.07] pb-2.5">
                <span className="flex items-center gap-2 text-slate-500">
                  <MapPin className="h-3.5 w-3.5 text-gold" aria-hidden="true" /> Current city
                </span>
                <span className="text-slate-200">{world.city || "—"}</span>
              </li>
              <li className="flex items-center justify-between gap-3 border-b border-white/[0.07] pb-2.5">
                <span className="flex items-center gap-2 text-slate-500">
                  <Home className="h-3.5 w-3.5 text-gold" aria-hidden="true" /> Digital home
                </span>
                <span className="text-slate-200">{world.home || "None yet"}</span>
              </li>
              <li className="flex items-center justify-between gap-3">
                <span className="flex items-center gap-2 text-slate-500">
                  <Compass className="h-3.5 w-3.5 text-gold" aria-hidden="true" /> Cities visited
                </span>
                <span className="mono text-slate-200">{world.cities_visited ?? 0}</span>
              </li>
            </ul>
            <div className="mt-5 flex gap-3">
              <Link to="/world"><QuietButton>Travel</QuietButton></Link>
              <Link to="/market"><QuietButton>Marketplace</QuietButton></Link>
            </div>
          </Panel>

          <Panel className="rounded-2xl" testId="dashboard-portfolio-card">
            <SectionHeading eyebrow="Your wealth" title="Digital portfolio" />
            <p className="mono text-2xl font-semibold text-gold-deep" data-testid="dashboard-portfolio-value">
              {formatAlex(portfolio?.estimated_current_value)} <span className="text-sm">ALEX</span>
            </p>
            <p className="mt-1 text-[11px] text-slate-500">
              {portfolio?.total_assets ?? 0} assets held inside the Alexander world
            </p>
            <div className="mt-5 grid grid-cols-2 gap-3">
              <StatTile label="Available" value={wallet ? formatAlexCompact(wallet.available ?? wallet.balance) : "—"} />
              <StatTile label="Locked" value={wallet ? formatAlexCompact(wallet.locked ?? 0) : "—"}
                hint="Escrow and holds" />
            </div>
            <Link to="/wallet" className="mt-4 inline-block"><QuietButton>Open wallet</QuietButton></Link>
          </Panel>
        </section>
      </div>

      {/* ---------------- Zone 3: signals (collapses below on tablet/mobile) ---------------- */}
      <aside className="min-w-0 space-y-6" data-testid="dashboard-right-panel">
        {challenges.length > 0 && (
          <div className="space-y-3">
            <p className="eyebrow">Today in Alexander</p>
            {challenges.map((challenge) => (
              <ChallengeCard key={challenge.challenge_code} challenge={challenge}
                onClaim={claim} busy={claiming === challenge.challenge_code} />
            ))}
          </div>
        )}

        <Panel className="rounded-2xl" testId="dashboard-society-card">
          <SectionHeading eyebrow="Your society" title="Citizens"
            action={<Users className="h-4 w-4 text-gold" aria-hidden="true" />} />
          <div className="mb-4 grid grid-cols-3 gap-2 text-center">
            <div>
              <p className="mono text-base font-semibold text-slate-100">{society.counts?.connections ?? 0}</p>
              <p className="eyebrow mt-1">Links</p>
            </div>
            <div>
              <p className="mono text-base font-semibold text-slate-100">{society.unread_messages ?? 0}</p>
              <p className="eyebrow mt-1">Unread</p>
            </div>
            <div>
              <p className="mono text-base font-semibold text-slate-100">{society.city_population ?? 0}</p>
              <p className="eyebrow mt-1">In city</p>
            </div>
          </div>
          <ul className="space-y-1">
            {(society.nearby || []).slice(0, 4).map((citizen) => (
              <li key={citizen.alexander_id}><CitizenRow citizen={citizen} /></li>
            ))}
          </ul>
          {!(society.nearby || []).length && (
            <p className="text-[11px] text-slate-500">No citizens are publicly visible nearby.</p>
          )}
          <Link to="/citizens" className="mt-4 inline-block"><QuietButton>Discover citizens</QuietButton></Link>
        </Panel>

        <Panel className="rounded-2xl" testId="dashboard-activity-card">
          <SectionHeading eyebrow="Activity" title="The world moves" />
          {activity.length ? (
            <ul className="space-y-3" data-testid="dashboard-activity-list">
              {activity.map((item) => (
                <li key={item.activity_id} className="border-b border-white/[0.07] pb-2.5 last:border-0">
                  <p className="text-[13px] leading-snug text-slate-300">
                    <Link to={`/citizen/${item.actor?.alexander_id}`}
                      className="mono text-gold-light hover:underline">
                      {item.actor?.alexander_id}
                    </Link>{" "}
                    {item.message}
                  </p>
                  <p className="mono mt-1 text-[10px] uppercase tracking-[0.14em] text-slate-600">
                    {formatRelative(item.created_at)}
                  </p>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-[11px] text-slate-500">
              Follow citizens to watch their digital lives unfold.
            </p>
          )}
        </Panel>

        <p className="text-[10px] leading-relaxed text-slate-600" data-testid="dashboard-disclaimer">
          {data?.disclaimer}
        </p>
      </aside>
    </div>
  );
}
