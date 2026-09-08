import { useState } from "react";
import { ArrowDownLeft, ArrowUpRight } from "lucide-react";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { EmptyState, InlineLoader } from "@/components/alexander/States";
import { FieldRow } from "@/components/alexander/Panel";
import { StatusBadge } from "@/components/alexander/StatusBadge";
import { formatAlex, formatDateTime } from "@/lib/format";
import { cn } from "@/lib/utils";

export const TRANSACTION_FILTERS = ["ALL", "RECEIVED", "SENT", "SYSTEM", "PENDING", "FAILED"];

const label = (type) => String(type || "").replace(/_/g, " ");

export const TransactionList = ({ items, loading, filter, onFilterChange, hasMore, onLoadMore }) => {
  const [selected, setSelected] = useState(null);

  return (
    <div data-testid="transaction-list">
      <div className="mb-6 flex flex-wrap gap-2" role="group" aria-label="Transaction filters">
        {TRANSACTION_FILTERS.map((option) => (
          <button key={option} type="button" data-testid={`transaction-filter-${option.toLowerCase()}`}
            onClick={() => onFilterChange(option)} aria-pressed={filter === option}
            className={cn(
              "mono rounded-full border px-4 py-1.5 text-[10px] uppercase tracking-[0.18em] transition-colors",
              filter === option
                ? "border-gold/50 text-gold-light"
                : "border-white/10 text-slate-500 hover:border-gold/25 hover:text-slate-300"
            )}>
            {option}
          </button>
        ))}
      </div>

      {loading && <InlineLoader label="Reading the ledger…" />}

      {!loading && items.length === 0 && (
        <EmptyState title="No transactions yet."
          message="Transactions appear here as ALEX moves in and out of your wallet."
          testId="transaction-empty-state" />
      )}

      {!loading && items.length > 0 && (
        <ul className="divide-y divide-white/5">
          {items.map((item) => {
            const incoming = item.direction === "CREDIT";
            return (
              <li key={item.transaction_id}>
                <button type="button" onClick={() => setSelected(item)}
                  data-testid={`transaction-row-${item.transaction_id}`}
                  className="flex w-full items-center gap-4 py-4 text-left transition-colors hover:bg-white/[0.02]">
                  <span className={cn(
                    "grid h-9 w-9 shrink-0 place-items-center rounded-full border",
                    incoming ? "border-emerald-400/30 text-emerald-300" : "border-amber-400/25 text-amber-300"
                  )}>
                    {incoming ? <ArrowDownLeft className="h-4 w-4" /> : <ArrowUpRight className="h-4 w-4" />}
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="block text-sm text-slate-200">{label(item.transaction_type)}</span>
                    <span className="mono block truncate text-xs text-slate-500">
                      {item.counterparty_alexander_id || item.reference_id || "System"} · {formatDateTime(item.created_at)}
                    </span>
                  </span>
                  <span className="text-right">
                    <span className={cn("mono block text-sm", incoming ? "text-emerald-300" : "text-slate-200")}>
                      {incoming ? "+" : "-"}{formatAlex(item.amount)}
                    </span>
                    <span className="mono block text-[10px] uppercase tracking-[0.18em] text-slate-500">
                      {item.status}
                    </span>
                  </span>
                </button>
              </li>
            );
          })}
        </ul>
      )}

      {hasMore && !loading && (
        <Button variant="outline" onClick={onLoadMore} data-testid="transaction-load-more"
          className="mt-6 h-10 rounded-full border-white/15 bg-transparent text-slate-300 hover:border-gold/40 hover:text-gold-light">
          Load more
        </Button>
      )}

      <Dialog open={Boolean(selected)} onOpenChange={(open) => !open && setSelected(null)}>
        <DialogContent data-testid="transaction-detail-dialog"
          className="border-white/10 bg-[rgba(15,15,20,0.97)] backdrop-blur-xl sm:max-w-lg">
          <DialogHeader>
            <DialogTitle className="display text-xl text-slate-100">Transaction</DialogTitle>
          </DialogHeader>
          {selected && (
            <dl>
              <FieldRow label="Amount" mono testId="transaction-detail-amount"
                value={`${selected.direction === "CREDIT" ? "+" : "-"}${formatAlex(selected.amount)} ${selected.currency}`} />
              <FieldRow label="Type" value={label(selected.transaction_type)} testId="transaction-detail-type" />
              <FieldRow label="Status" testId="transaction-detail-status"
                value={<StatusBadge status={selected.status === "COMPLETED" ? "COMPLETED" : selected.status} />} />
              <FieldRow label="Counterparty" mono testId="transaction-detail-counterparty"
                value={selected.counterparty_alexander_id || "System"} />
              <FieldRow label="Reference" value={`${selected.reference_type || "—"}${selected.reference_id ? ` · ${selected.reference_id}` : ""}`}
                testId="transaction-detail-reference" />
              <FieldRow label="Description" value={selected.description || "—"} testId="transaction-detail-description" />
              <FieldRow label="Created" value={formatDateTime(selected.created_at)} testId="transaction-detail-created" />
              <FieldRow label="Completed" value={formatDateTime(selected.completed_at)} testId="transaction-detail-completed" />
              <FieldRow label="Transaction ID" mono value={selected.transaction_id} testId="transaction-detail-id" />
            </dl>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
};
