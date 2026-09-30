import React, { useState } from "react";
import { Flag } from "lucide-react";
import {
  Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { api, apiMessage } from "@/lib/api";
import { toast } from "sonner";
import { cn } from "@/lib/utils";

const REASONS = [
  { value: "SPAM", label: "Spam" },
  { value: "HARASSMENT", label: "Harassment" },
  { value: "IMPERSONATION", label: "Impersonation" },
  { value: "SCAM", label: "Scam" },
  { value: "INAPPROPRIATE_CONTENT", label: "Inappropriate content" },
  { value: "UNWANTED_CONTACT", label: "Unwanted contact" },
  { value: "SUSPICIOUS_BEHAVIOR", label: "Suspicious behavior" },
  { value: "UNDERAGE", label: "May be under 18" },
  { value: "OTHER", label: "Other" },
];

/** Reporting is easy to reach but never visually dominant. */
export const ReportDialog = ({ alexanderId, targetType = "CITIZEN", targetId, trigger }) => {
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState("SPAM");
  const [description, setDescription] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    setBusy(true);
    try {
      const { data } = await api.post("/social/reports", {
        target_type: targetType,
        alexander_id: alexanderId,
        target_id: targetId,
        reason,
        description: description.trim() || undefined,
      });
      toast.success(data?.message || "Report submitted.");
      setOpen(false);
      setDescription("");
    } catch (err) {
      toast.error(apiMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        {trigger || (
          <button type="button" data-testid="report-open-button"
            className="mono inline-flex items-center gap-1.5 text-[10px] uppercase tracking-[0.16em] text-slate-500 transition-colors hover:text-rose-300">
            <Flag className="h-3 w-3" aria-hidden="true" /> Report
          </button>
        )}
      </DialogTrigger>
      <DialogContent data-testid="report-dialog"
        className="border-white/10 bg-[rgba(15,15,20,0.98)] backdrop-blur-xl sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="display text-lg text-slate-100">Report to Alexander</DialogTitle>
          <DialogDescription className="text-sm text-slate-400">
            Reports are reviewed by the Alexander moderation team. Your identity is not shared with
            the reported citizen.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-5">
          <div className="space-y-2">
            <Label className="text-xs uppercase tracking-[0.18em] text-slate-400">Reason</Label>
            <div className="flex flex-wrap gap-2">
              {REASONS.map((option) => (
                <button key={option.value} type="button"
                  data-testid={`report-reason-${option.value}`}
                  onClick={() => setReason(option.value)}
                  aria-pressed={reason === option.value}
                  className={cn(
                    "mono rounded-full border px-3 py-1.5 text-[10px] uppercase tracking-[0.16em] transition-colors",
                    reason === option.value
                      ? "border-gold/50 text-gold-light"
                      : "border-white/10 text-slate-500 hover:border-gold/25 hover:text-slate-300"
                  )}>
                  {option.label}
                </button>
              ))}
            </div>
          </div>
          <div className="space-y-2">
            <Label htmlFor="report-description" className="text-xs uppercase tracking-[0.18em] text-slate-400">
              Details (optional)
            </Label>
            <Textarea id="report-description" maxLength={1000} value={description}
              data-testid="report-description-input"
              onChange={(event) => setDescription(event.target.value)}
              className="min-h-[90px] border-white/10 bg-white/[0.03] text-slate-100" />
          </div>
          <Button onClick={submit} disabled={busy} data-testid="report-submit-button"
            className="h-11 w-full rounded-full bg-gold text-obsidian hover:bg-gold-light active:scale-95">
            {busy ? "Sending…" : "Submit report"}
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  );
};
