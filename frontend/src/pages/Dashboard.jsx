import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Panel } from "@/components/alexander/Panel";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";
import { AlexBalance } from "@/components/alexander/AlexBalance";
import { AvatarOrb } from "@/components/alexander/AvatarOrb";
import { StatusBadge } from "@/components/alexander/StatusBadge";
import { ComingSoonCard } from "@/components/alexander/ComingSoonCard";
import { COMING_SOON } from "@/constants/navigation";
import { useAuth } from "@/context/AuthContext";
import { formatDate, formatAlex } from "@/lib/format";

export default function Dashboard() {
  const { session } = useAuth();
  const identity = session?.identity;
  const wallet = session?.wallet;
  const [portfolio, setPortfolio] = useState(null);

  useEffect(() => {
    api.get("/assets/portfolio").then(({ data }) => setPortfolio(data)).catch(() => setPortfolio(null));
  }, []);

  return (
    <div data-testid="dashboard-page" className="space-y-12">
      <section className="animate-rise">
        <p className="eyebrow mb-4">Phase One · Foundation</p>
        <h1 className="display text-4xl font-semibold text-slate-100 sm:text-5xl">Welcome to Alexander.</h1>
        <p className="mt-4 max-w-2xl text-sm leading-relaxed text-slate-400">
          Your identity is issued and your wallet is live. The world beyond opens in later phases.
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
          <div className="flex flex-wrap items-end justify-between gap-6">
            <div>
              <p className="eyebrow mb-4">World holdings</p>
              <AlexBalance balance={portfolio?.estimated_current_value} testId="dashboard-portfolio-value" />
              <p className="mt-3 text-xs text-slate-500" data-testid="dashboard-portfolio-summary">
                {portfolio ? `${portfolio.total_assets} asset${portfolio.total_assets === 1 ? "" : "s"} · ${portfolio.assets_listed} listed` : "Loading holdings…"}
              </p>
            </div>
            <div className="flex flex-wrap gap-3">
              <Button asChild data-testid="dashboard-market-button"
                className="h-11 rounded-full bg-gold px-6 text-obsidian hover:bg-gold-light active:scale-95">
                <Link to="/market">Explore the Market</Link>
              </Button>
              <Button asChild variant="outline" data-testid="dashboard-assets-button"
                className="h-11 rounded-full border-white/15 bg-transparent px-6 text-slate-300 hover:border-gold/40 hover:text-gold-light">
                <Link to="/assets">Your Assets</Link>
              </Button>
            </div>
          </div>
        </Panel>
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
