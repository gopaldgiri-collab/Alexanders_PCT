import { useState } from "react";
import { Link } from "react-router-dom";
import { AuthLayout } from "@/components/alexander/AuthLayout";
import { FormError } from "@/components/alexander/FormError";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { api, apiMessage } from "@/lib/api";

export default function ForgotPassword() {
  const [email, setEmail] = useState("");
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);

  const submit = async (event) => {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const { data } = await api.post("/auth/forgot-password", { email });
      setResult(data);
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthLayout
      eyebrow="Account recovery"
      title="Reset your password."
      subtitle="Enter the email tied to your private account."
      footer={
        <Link to="/login" data-testid="forgot-to-login-link" className="text-gold-light hover:underline">
          Back to sign in
        </Link>
      }
    >
      {result ? (
        <div data-testid="forgot-result" className="glass-panel rounded-lg p-6">
          <p className="text-sm text-slate-300">{result.message}</p>
          {result.reset_token && (
            <div className="mt-6">
              <p className="eyebrow mb-2">Development delivery</p>
              <p className="mono break-all rounded-md border border-gold/20 bg-white/[0.03] p-3 text-xs text-gold-light" data-testid="forgot-reset-token">
                {result.reset_token}
              </p>
              <Button asChild className="mt-6 h-11 w-full rounded-full bg-gold text-obsidian hover:bg-gold-light" data-testid="forgot-continue-button">
                <Link to={`/reset-password?token=${encodeURIComponent(result.reset_token)}`}>Continue to reset</Link>
              </Button>
            </div>
          )}
        </div>
      ) : (
        <form onSubmit={submit} className="space-y-5" noValidate>
          <div className="space-y-2">
            <Label htmlFor="email" className="text-xs uppercase tracking-[0.18em] text-slate-400">Email</Label>
            <Input id="email" type="email" required autoComplete="email" data-testid="forgot-email-input"
              value={email} onChange={(e) => setEmail(e.target.value)}
              className="h-11 border-white/10 bg-white/[0.03] text-slate-100" />
          </div>
          <FormError message={error} testId="forgot-error" />
          <Button type="submit" disabled={busy} data-testid="forgot-submit-button"
            className="h-11 w-full rounded-full bg-gold text-obsidian hover:bg-gold-light active:scale-95">
            {busy ? "Requesting…" : "Request reset token"}
          </Button>
        </form>
      )}
    </AuthLayout>
  );
}
