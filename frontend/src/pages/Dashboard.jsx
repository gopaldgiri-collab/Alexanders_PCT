import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Panel } from "@/components/alexander/Panel";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";
import { AlexBalance } from "@/components/alexander/AlexBalance";
import { AvatarOrb } from "@/components/alexander/AvatarOrb";
import { StatusBadge } from "@/components/alexander/StatusBadge";
import { ComingSoonCard } from "@/components/alexander/ComingSoonCard";
import { CitizenRow } from "@/components/alexander/CitizenCard";
import { COMING_SOON } from "@/constants/navigation";
import { useAuth } from "@/context/AuthContext";
import { formatDate, formatAlex, formatRelative } from "@/lib/format";

export default function Dashboard() {
  const { session } = useAuth();
  const identity = session?.identity;
  const wallet = session?.wallet;
  const [portfolio, setPortfolio] = useState(null);
  const [world, setWorld] = useState(null);
  const [nearby, setNearby] = useState(null);
  const [activity, setActivity] = useState([]);

  useEffect(() => {
    api.get("/assets/portfolio").then(({ data }) => setPortfolio(data)).catch(() => setPortfolio(null));
    api.get("/location/me").then(({ data }) => setWorld(data)).catch(() => setWorld(null));
    api.get("/citizens/nearby", { params: { limit: 6 } })
      .then(({ data }) => setNearby(data)).catch(() => setNearby(null));
    api.get("/activity", { params: { scope: "FOLLOWING", page_size: 6 } })
      .then(({ data }) => setActivity(data.items || [])).catch(() => setActivity([]));
  }, []);

  return (
    <div data-testid="dashboard-page" className="space-y-12">
      <section className="animate-rise">
        <p className="eyebrow mb-4">Your digital life</p>
        <h1 className="display text-4xl font-semibold text-slate-100 sm:text-5xl">Welcome to Alexander.</h1>
        <p className="mt-4 max-w-2xl text-sm leading-relaxed text-slate-400">
          Your identity is issued, your wallet is live and the world is open. Explore cities, build
          your portfolio and meet the citizens who live here.
        </p>
      </section>

      <section className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
        <Panel testId="dashboard-identity-card">
          <p className="eyebrow mb-4">Your Alexander ID</p>
          <p data-testid="dashboard-alexander-id" className="mono text-2xl text-gold-light">
            {identity?.alexander_id || "—"}
          </p>
          <p className="mt-4 text-xs text-slate-500">
            Issued {formatDate(identity?.created_at)} · Permanent
          </p>
        </Panel>

        <Panel testId="dashboard-wallet-card">
          <p className="eyebrow mb-4">ALEX Balance</p>
          <AlexBalance balance={wallet?.total ?? wallet?.balance} currency={wallet?.currency} testId="dashboard-alex-balance" />
          <p className="mono mt-4 text-xs text-slate-500" data-testid="dashboard-balance-breakdown">
            {formatAlex(wallet?.available)} available · {formatAlex(wallet?.locked)} locked
          </p>
          <p className="mt-2 text-xs text-slate-500">Server-authoritative · every movement is ledgered</p>
        </Panel>

        <Panel testId="dashboard-avatar-card">
          <p className="eyebrow mb-4">Your Avatar</p>
          <div className="flex items-center gap-5">
            <AvatarOrb src={session?.avatar?.image_url} size="lg" testId="dashboard-avatar" />
            <div>
              <StatusBadge status={session?.account?.status} testId="dashboard-account-status" />
              <p className="mt-3 text-sm text-slate-300">{identity?.tagline || "No tagline yet."}</p>
            </div>
          </div>
        </Panel>

        <Panel testId="dashboard-portfolio-card" className="md:col-span-2 lg:col-span-3">
          <div className="grid grid-cols-1 gap-8 lg:grid-cols-4">
            <div>
              <p className="eyebrow mb-3">Currently in</p>
              <p className="display text-lg text-slate-100" data-testid="dashboard-current-city">
                {world?.current_location?.city || "—"}
              </p>
              <p className="mt-1 text-xs text-slate-500">{world?.current_location?.country || ""}</p>
            </div>
            <div>
              <p className="eyebrow mb-3">My home</p>
              <p className="display text-lg text-slate-100" data-testid="dashboard-home">
                {world?.home?.name || "Not set"}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {world?.home ? `${world.home.city}, ${world.home.country}` : "Find your first residence"}
              </p>
            </div>
            <div>
              <p className="eyebrow mb-3">Digital wealth</p>
              <AlexBalance balance={portfolio?.estimated_current_value} testId="dashboard-portfolio-value" />
              <p className="mt-2 text-xs text-slate-500" data-testid="dashboard-portfolio-summary">
                {portfolio ? `${portfolio.total_assets} asset${portfolio.total_assets === 1 ? "" : "s"} · ${portfolio.assets_listed} listed` : "Loading holdings…"}
              </p>
            </div>
            <div className="flex flex-col justify-end gap-3">
              <Button asChild data-testid="dashboard-world-button"
                className="h-11 rounded-full bg-gold px-6 text-obsidian hover:bg-gold-light active:scale-95">
                <Link to="/world">Explore World</Link>
              </Button>
              <Button asChild variant="outline" data-testid="dashboard-market-button"
                className="h-11 rounded-full border-white/15 bg-transparent px-6 text-slate-300 hover:border-gold/40 hover:text-gold-light">
                <Link to="/market">Market</Link>
              </Button>
            </div>
          </div>
        </Panel>
      </section>

      <section>
        <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="eyebrow mb-2">Digital society</p>
            <h2 className="display text-xl text-slate-100 sm:text-2xl">People live here</h2>
          </div>
          <Link to="/citizens" data-testid="dashboard-citizens-link"
            className="mono text-[10px] uppercase tracking-[0.16em] text-slate-500 hover:text-gold-light">
            Discover citizens
          </Link>
        </div>
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <Panel testId="dashboard-nearby-card">
            <p className="eyebrow mb-4">
              Citizens in {nearby?.city?.name || world?.current_location?.city || "your city"}
              {nearby?.citizen_count ? ` · ${nearby.citizen_count.toLocaleString()}` : ""}
            </p>
            {nearby?.items?.length ? (
              <ul className="space-y-1" data-testid="dashboard-nearby-list">
                {nearby.items.slice(0, 5).map((citizen) => (
                  <li key={citizen.alexander_id}>
                    <CitizenRow citizen={citizen} />
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-slate-500" data-testid="dashboard-nearby-empty">
                No citizens are publicly visible here yet. Travel the world to meet more citizens.
              </p>
            )}
          </Panel>

          <Panel testId="dashboard-activity-card">
            <p className="eyebrow mb-4">Your digital journey</p>
            {activity.length ? (
              <ul className="space-y-3" data-testid="dashboard-activity-list">
                {activity.slice(0, 6).map((item) => (
                  <li key={item.activity_id} className="border-b border-white/5 pb-2">
                    <p className="text-sm text-slate-300">
                      <span className="mono text-gold-light">{item.actor?.alexander_id}</span>{" "}
                      {item.message}
                    </p>
                    <p className="mono mt-1 text-[10px] uppercase tracking-[0.16em] text-slate-600">
                      {formatRelative(item.created_at)}
                    </p>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-slate-500" data-testid="dashboard-activity-empty">
                Follow other citizens to see their journeys, or travel to begin your own.
              </p>
            )}
          </Panel>
        </div>
      </section>

      <section>
        <div className="mb-6 flex items-end justify-between">
          <div>
            <p className="eyebrow mb-2">The world ahead</p>
            <h2 className="display text-xl text-slate-100 sm:text-2xl">Modules arriving in later phases</h2>
          </div>
        </div>
        <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4" data-testid="coming-soon-grid">
          {COMING_SOON.map((m) => (
            <ComingSoonCard key={m.id} module={m} />
          ))}
        </div>
      </section>
    </div>
  );
}
