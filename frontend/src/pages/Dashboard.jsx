import { Panel } from "@/components/alexander/Panel";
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
