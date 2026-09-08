import { useCallback, useEffect, useState } from "react";
import { Panel, PanelHeading, FieldRow } from "@/components/alexander/Panel";
import { AlexBalance } from "@/components/alexander/AlexBalance";
import { ErrorState, InlineLoader } from "@/components/alexander/States";
import { StatusBadge } from "@/components/alexander/StatusBadge";
import { TransferDialog } from "@/components/alexander/TransferDialog";
import { TransactionList } from "@/components/alexander/TransactionList";
import { api, apiMessage } from "@/lib/api";
import { formatAlex, formatAlexCompact, formatDateTime } from "@/lib/format";
import { useAuth } from "@/context/AuthContext";

export default function Wallet() {
  const { refresh } = useAuth();
  const [wallet, setWallet] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const [filter, setFilter] = useState("ALL");
  const [items, setItems] = useState([]);
  const [cursor, setCursor] = useState(null);
  const [hasMore, setHasMore] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(true);

  const loadWallet = useCallback(async () => {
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
  }, []);

  const loadHistory = useCallback(async (kind, nextCursor = null) => {
    setHistoryLoading(true);
    try {
      const { data } = await api.get("/wallet/transactions", {
        params: { filter: kind, cursor: nextCursor, limit: 20 },
      });
      setItems((prev) => (nextCursor ? [...prev, ...data.items] : data.items));
      setCursor(data.next_cursor);
      setHasMore(data.has_more);
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setHistoryLoading(false);
    }
  }, []);

  useEffect(() => { loadWallet(); }, [loadWallet]);
  useEffect(() => { loadHistory(filter); }, [filter, loadHistory]);

  const onTransferred = async (updatedWallet) => {
    setWallet((prev) => ({ ...prev, ...updatedWallet }));
    await Promise.all([loadHistory(filter), refresh()]);
  };

  const changeFilter = (next) => {
    setCursor(null);
    setFilter(next);
  };

  return (
    <div data-testid="wallet-page" className="space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-6">
        <div>
          <p className="eyebrow mb-3">Treasury</p>
          <h1 className="display text-3xl text-slate-100 sm:text-4xl">Wallet</h1>
        </div>
        {wallet && wallet.status === "ACTIVE" && (
          <TransferDialog limits={wallet.limits} onTransferred={onTransferred} />
        )}
      </div>

      {loading && <InlineLoader label="Reading your balance…" />}
      {!loading && error && !wallet && <ErrorState message={error} onRetry={loadWallet} testId="wallet-error" />}

      {!loading && wallet && (
        <>
          <Panel testId="wallet-balance-card">
            <div className="grid grid-cols-1 gap-8 sm:grid-cols-3">
              <div>
                <p className="eyebrow mb-3">Available</p>
                <AlexBalance balance={wallet.available} currency={wallet.currency} testId="wallet-available-balance" />
                <p className="mono mt-2 text-xs text-slate-500" data-testid="wallet-available-compact">
                  {formatAlexCompact(wallet.available)} ALEX
                </p>
              </div>
              <div>
                <p className="eyebrow mb-3">Locked</p>
                <AlexBalance balance={wallet.locked} currency={wallet.currency} size="sm" testId="wallet-locked-balance" />
                <p className="mt-2 text-xs text-slate-500">Reserved by future world operations</p>
              </div>
              <div>
                <p className="eyebrow mb-3">Total</p>
                <AlexBalance balance={wallet.total} currency={wallet.currency} testId="wallet-total-balance" />
                <p className="mono mt-2 text-xs text-slate-500" data-testid="wallet-total-compact">
                  {formatAlexCompact(wallet.total)} ALEX
                </p>
              </div>
            </div>
            <div className="mt-8 flex flex-wrap items-center gap-4">
              <StatusBadge status={wallet.status} testId="wallet-status-badge" />
              <span className="text-xs text-slate-500">
                Server-authoritative · every movement is written to the immutable ALEX ledger
              </span>
            </div>
          </Panel>

          <div className="grid grid-cols-1 gap-8 lg:grid-cols-3">
            <Panel testId="wallet-history-card" className="lg:col-span-2">
              <PanelHeading eyebrow="Ledger" title="Transaction history"
                description="Your own transactions only. Records are immutable once completed." />
              <TransactionList items={items} loading={historyLoading} filter={filter}
                onFilterChange={changeFilter} hasMore={hasMore}
                onLoadMore={() => loadHistory(filter, cursor)} />
            </Panel>

            <Panel testId="wallet-meta-card">
              <PanelHeading eyebrow="Record" title="Wallet record" />
              <dl>
                <FieldRow label="Currency" value={wallet.currency} mono testId="wallet-meta-currency" />
                <FieldRow label="Status" value={wallet.status} testId="wallet-meta-status" />
                <FieldRow label="Initialized" value={formatDateTime(wallet.initialized_at)} testId="wallet-meta-initialized" />
                <FieldRow label="Min transfer" mono value={`${formatAlex(wallet.limits?.min_transfer)} ALEX`} testId="wallet-meta-min" />
                <FieldRow label="Max transfer" mono value={`${formatAlex(wallet.limits?.max_transfer)} ALEX`} testId="wallet-meta-max" />
                <FieldRow label="Daily limit" mono value={`${formatAlex(wallet.limits?.daily_transfer_limit)} ALEX`} testId="wallet-meta-daily" />
              </dl>
            </Panel>
          </div>
        </>
      )}
    </div>
  );
}
