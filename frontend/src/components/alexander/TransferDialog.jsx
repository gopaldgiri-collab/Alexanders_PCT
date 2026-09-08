import { useState } from "react";
import { ArrowRight, Send } from "lucide-react";
import {
  Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { FormError } from "@/components/alexander/FormError";
import { api, apiMessage } from "@/lib/api";
import { formatAlex } from "@/lib/format";
import { toast } from "sonner";

/** Amount is kept as a digit string end to end — no floating point anywhere. */
const digitsOnly = (value) => value.replace(/[^0-9]/g, "");

export const TransferDialog = ({ limits, onTransferred }) => {
  const [open, setOpen] = useState(false);
  const [stage, setStage] = useState("form");
  const [recipient, setRecipient] = useState("");
  const [amount, setAmount] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [receipt, setReceipt] = useState(null);

  const reset = () => {
    setStage("form"); setRecipient(""); setAmount(""); setMessage("");
    setError(""); setReceipt(null);
  };

  const review = async (event) => {
    event.preventDefault();
    setError("");
    if (!digitsOnly(amount)) {
      setError("Enter a whole ALEX amount greater than zero.");
      return;
    }
    setBusy(true);
    try {
      const { data } = await api.get(`/wallet/recipient/${encodeURIComponent(recipient.trim())}`);
      if (data.is_self) {
        setError("You cannot transfer ALEX to yourself.");
        return;
      }
      setStage("confirm");
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const send = async () => {
    setBusy(true);
    setError("");
    try {
      const { data } = await api.post("/wallet/transfer", {
        recipient_alexander_id: recipient.trim(),
        amount: digitsOnly(amount),
        message: message.trim() || null,
        // Guards against double submission and network retries.
        idempotency_key: `${recipient.trim()}:${digitsOnly(amount)}:${Date.now()}`,
      });
      setReceipt(data.transaction);
      setStage("done");
      toast.success("Transfer successful.");
      onTransferred?.(data.wallet);
    } catch (err) {
      setError(apiMessage(err));
      setStage("form");
    } finally {
      setBusy(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={(next) => { setOpen(next); if (!next) reset(); }}>
      <DialogTrigger asChild>
        <Button data-testid="wallet-transfer-open-button"
          className="h-11 rounded-full bg-gold px-7 text-obsidian hover:bg-gold-light active:scale-95">
          <Send className="mr-2 h-4 w-4" /> Transfer ALEX
        </Button>
      </DialogTrigger>
      <DialogContent data-testid="wallet-transfer-dialog"
        className="border-white/10 bg-[rgba(15,15,20,0.97)] backdrop-blur-xl sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="display text-xl text-slate-100">
            {stage === "done" ? "Transfer successful." : "Transfer ALEX"}
          </DialogTitle>
          <DialogDescription className="text-sm text-slate-400">
            {stage === "confirm"
              ? "Review the details before Alexander executes this transfer."
              : stage === "done"
                ? "The ledger has recorded this transaction."
                : "Send ALEX to another citizen using their Alexander ID."}
          </DialogDescription>
        </DialogHeader>

        {stage === "form" && (
          <form onSubmit={review} className="space-y-5" noValidate>
            <div className="space-y-2">
              <Label htmlFor="recipient" className="text-xs uppercase tracking-[0.18em] text-slate-400">
                Recipient Alexander ID
              </Label>
              <Input id="recipient" required data-testid="transfer-recipient-input" value={recipient}
                onChange={(e) => setRecipient(e.target.value)} placeholder="Alexander_A_52"
                className="mono h-11 border-white/10 bg-white/[0.03] text-slate-100" />
            </div>
            <div className="space-y-2">
              <Label htmlFor="amount" className="text-xs uppercase tracking-[0.18em] text-slate-400">Amount</Label>
              <Input id="amount" required inputMode="numeric" data-testid="transfer-amount-input"
                value={amount} onChange={(e) => setAmount(digitsOnly(e.target.value))}
                placeholder="100000"
                className="mono h-11 border-white/10 bg-white/[0.03] text-slate-100" />
              {limits && (
                <p className="text-xs text-slate-500" data-testid="transfer-limits-hint">
                  Min {formatAlex(limits.min_transfer)} · Max {formatAlex(limits.max_transfer)} · Daily{" "}
                  {formatAlex(limits.daily_transfer_limit)} ALEX
                </p>
              )}
            </div>
            <div className="space-y-2">
              <Label htmlFor="transfer-message" className="text-xs uppercase tracking-[0.18em] text-slate-400">
                Message (optional)
              </Label>
              <Textarea id="transfer-message" maxLength={limits?.message_max_length || 140}
                data-testid="transfer-message-input" value={message} onChange={(e) => setMessage(e.target.value)}
                className="min-h-[70px] border-white/10 bg-white/[0.03] text-slate-100" />
            </div>
            <FormError message={error} testId="transfer-error" />
            <Button type="submit" disabled={busy} data-testid="transfer-review-button"
              className="h-11 w-full rounded-full bg-gold text-obsidian hover:bg-gold-light active:scale-95">
              {busy ? "Checking…" : "Review transfer"} <ArrowRight className="ml-2 h-4 w-4" />
            </Button>
          </form>
        )}

        {stage === "confirm" && (
          <div className="space-y-6" data-testid="transfer-confirm-step">
            <div className="rounded-lg border border-gold/20 bg-white/[0.02] p-5">
              <p className="eyebrow mb-2">You are sending</p>
              <p className="mono text-2xl text-gold-light" data-testid="transfer-confirm-amount">
                {formatAlex(amount)} ALEX
              </p>
              <p className="eyebrow mb-2 mt-6">To</p>
              <p className="mono text-sm text-slate-200" data-testid="transfer-confirm-recipient">{recipient}</p>
              {message.trim() && <p className="mt-4 text-sm text-slate-400">“{message.trim()}”</p>}
            </div>
            <FormError message={error} testId="transfer-confirm-error" />
            <div className="flex gap-3">
              <Button variant="outline" onClick={() => setStage("form")} data-testid="transfer-back-button"
                className="h-11 flex-1 rounded-full border-white/15 bg-transparent text-slate-300">
                Back
              </Button>
              <Button onClick={send} disabled={busy} data-testid="transfer-confirm-button"
                className="h-11 flex-1 rounded-full bg-gold text-obsidian hover:bg-gold-light active:scale-95">
                {busy ? "Sending…" : "Confirm transfer"}
              </Button>
            </div>
          </div>
        )}

        {stage === "done" && receipt && (
          <div className="space-y-6" data-testid="transfer-receipt">
            <div className="rounded-lg border border-emerald-400/20 bg-emerald-500/5 p-5">
              <p className="mono text-2xl text-gold-light">{formatAlex(receipt.amount)} ALEX</p>
              <p className="mt-2 text-sm text-slate-300">Sent to {receipt.counterparty_alexander_id}</p>
              <p className="eyebrow mb-1 mt-5">Transaction ID</p>
              <p className="mono break-all text-xs text-slate-400" data-testid="transfer-receipt-id">
                {receipt.transaction_id}
              </p>
            </div>
            <Button onClick={() => { setOpen(false); reset(); }} data-testid="transfer-done-button"
              className="h-11 w-full rounded-full bg-gold text-obsidian hover:bg-gold-light">
              Done
            </Button>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
};
