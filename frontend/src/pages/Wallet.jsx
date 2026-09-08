import { useEffect, useState } from "react";
import { Panel, PanelHeading, FieldRow } from "@/components/alexander/Panel";
import { AlexBalance } from "@/components/alexander/AlexBalance";
import { EmptyState, ErrorState, InlineLoader } from "@/components/alexander/States";
import { StatusBadge } from "@/components/alexander/StatusBadge";
import { api, apiMessage } from "@/lib/api";
import { formatDateTime } from "@/lib/format";

export default function Wallet() {
  const [wallet, setWallet] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const { data } = await api.get("/wallet");
      setWallet(data);
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  return (
    <div data-testid="wallet-page" className="space-y-8">
      <div>
        <p className="eyebrow mb-3">Treasury</p>
        <h1 className="display text-3xl text-slate-100 sm:text-4xl">Wallet</h1>
      </div>

      {loading && <InlineLoader label="Reading your balance…" />}
      {!loading && error && <ErrorState message={error} onRetry={load} testId="wallet-error" />}

      {!loading && wallet && (
        <>
          <Panel testId="wallet-balance-card">
            <p className="eyebrow mb-4">Available balance</p>
            <AlexBalance balance={wallet.balance} currency={wallet.currency} size="lg" testId="wallet-alex-balance" />
            <div className="mt-6 flex flex-wrap items-center gap-4">
              <StatusBadge status={wallet.status} testId="wallet-status-badge" />
              <span className="text-xs text-slate-500">Read-only in Phase 1 · spending arrives with the ALEX economy</span>
            </div>
          </Panel>

          <div className="grid grid-cols-1 gap-8 lg:grid-cols-2">
            <Panel testId="wallet-meta-card">
              <PanelHeading eyebrow="Record" title="Wallet record" />
              <dl>
                <FieldRow label="Currency" value={wallet.currency} mono testId="wallet-meta-currency" />
                <FieldRow label="Status" value={wallet.status} testId="wallet-meta-status" />
                <FieldRow label="Initialized" value={formatDateTime(wallet.initialized_at)} testId="wallet-meta-initialized" />
              </dl>
            </Panel>
            <Panel testId="wallet-activity-card">
              <PanelHeading eyebrow="Placeholder" title="Activity" />
              <EmptyState title="No transactions yet."
                message="The immutable ALEX ledger arrives in Phase 2."
                testId="wallet-activity-empty" />
            </Panel>
          </div>
        </>
      )}
    </div>
  );
}
