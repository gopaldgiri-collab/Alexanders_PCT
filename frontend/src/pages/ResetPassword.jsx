import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { AuthLayout } from "@/components/alexander/AuthLayout";
import { FormError } from "@/components/alexander/FormError";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { api, apiMessage } from "@/lib/api";

export default function ResetPassword() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const [token, setToken] = useState(params.get("token") || "");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (event) => {
    event.preventDefault();
    setError("");
    if (password !== confirm) {
      setError("Passwords do not match.");
      return;
    }
    setBusy(true);
    try {
      await api.post("/auth/reset-password", { token, password });
      navigate("/login", { replace: true, state: { notice: "Password updated. Please log in." } });
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthLayout
      eyebrow="Account recovery"
      title="Choose a new password."
      subtitle="Your reset token is valid for a short time only."
      footer={
        <Link to="/login" data-testid="reset-to-login-link" className="text-gold-light hover:underline">
          Back to sign in
        </Link>
      }
    >
      <form onSubmit={submit} className="space-y-5" noValidate>
        <div className="space-y-2">
          <Label htmlFor="token" className="text-xs uppercase tracking-[0.18em] text-slate-400">Reset token</Label>
          <Input id="token" required data-testid="reset-token-input" value={token}
            onChange={(e) => setToken(e.target.value)}
            className="mono h-11 border-white/10 bg-white/[0.03] text-xs text-slate-100" />
        </div>
        <div className="space-y-2">
          <Label htmlFor="password" className="text-xs uppercase tracking-[0.18em] text-slate-400">New password</Label>
          <Input id="password" type="password" required autoComplete="new-password" data-testid="reset-password-input"
            value={password} onChange={(e) => setPassword(e.target.value)}
            className="h-11 border-white/10 bg-white/[0.03] text-slate-100" />
        </div>
        <div className="space-y-2">
          <Label htmlFor="confirm" className="text-xs uppercase tracking-[0.18em] text-slate-400">Confirm new password</Label>
          <Input id="confirm" type="password" required autoComplete="new-password" data-testid="reset-confirm-input"
            value={confirm} onChange={(e) => setConfirm(e.target.value)}
            className="h-11 border-white/10 bg-white/[0.03] text-slate-100" />
        </div>
        <FormError message={error} testId="reset-error" />
        <Button type="submit" disabled={busy} data-testid="reset-submit-button"
          className="h-11 w-full rounded-full bg-gold text-obsidian hover:bg-gold-light active:scale-95">
          {busy ? "Updating…" : "Update password"}
        </Button>
      </form>
    </AuthLayout>
  );
}
