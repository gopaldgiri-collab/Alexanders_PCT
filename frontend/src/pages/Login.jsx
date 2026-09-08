import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { AuthLayout } from "@/components/alexander/AuthLayout";
import { FormError } from "@/components/alexander/FormError";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAuth } from "@/context/AuthContext";
import { apiMessage } from "@/lib/api";

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const from = location.state?.from?.pathname;

  const submit = async (event) => {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const session = await login(email, password);
      const complete = session?.account?.onboarding_status === "COMPLETED";
      navigate(complete ? from || "/dashboard" : "/onboarding", { replace: true });
    } catch (err) {
      setError(apiMessage(err, "We could not sign you in. Please try again."));
    } finally {
      setBusy(false);
    }
  };

  const googleLogin = () => {
    // REMINDER: DO NOT HARDCODE THE URL, OR ADD ANY FALLBACKS OR REDIRECT URLS, THIS BREAKS THE AUTH
    const redirectUrl = window.location.origin + "/dashboard";
    window.location.href = `https://auth.emergentagent.com/?redirect=${encodeURIComponent(redirectUrl)}`;
  };

  return (
    <AuthLayout
      eyebrow="Return to Alexander"
      title="Welcome back."
      subtitle="Sign in to your private account. Your public identity stays anonymous."
      footer={
        <>
          New here?{" "}
          <Link to="/register" data-testid="login-to-register-link" className="text-gold-light hover:underline">
            Create an account
          </Link>
        </>
      }
    >
      <form onSubmit={submit} className="space-y-5" noValidate>
        <div className="space-y-2">
          <Label htmlFor="email" className="text-xs uppercase tracking-[0.18em] text-slate-400">Email</Label>
          <Input
            id="email" type="email" required autoComplete="email" data-testid="login-email-input"
            value={email} onChange={(e) => setEmail(e.target.value)}
            className="h-11 border-white/10 bg-white/[0.03] text-slate-100"
          />
        </div>
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <Label htmlFor="password" className="text-xs uppercase tracking-[0.18em] text-slate-400">Password</Label>
            <Link to="/forgot-password" data-testid="login-forgot-link" className="text-xs text-slate-500 hover:text-gold-light">
              Forgot?
            </Link>
          </div>
          <Input
            id="password" type="password" required autoComplete="current-password" data-testid="login-password-input"
            value={password} onChange={(e) => setPassword(e.target.value)}
            className="h-11 border-white/10 bg-white/[0.03] text-slate-100"
          />
        </div>
        <FormError message={error} testId="login-error" />
        <Button type="submit" disabled={busy} data-testid="login-submit-button"
          className="h-11 w-full rounded-full bg-gold text-obsidian hover:bg-gold-light active:scale-95">
          {busy ? "Signing in…" : "Sign in"}
        </Button>
      </form>

      <div className="my-6 flex items-center gap-4">
        <span className="h-px flex-1 bg-white/10" />
        <span className="mono text-[10px] uppercase tracking-[0.24em] text-slate-600">or</span>
        <span className="h-px flex-1 bg-white/10" />
      </div>

      <Button variant="outline" onClick={googleLogin} data-testid="login-google-button"
        className="h-11 w-full rounded-full border-white/15 bg-transparent text-slate-200 hover:border-gold/40 hover:text-gold-light">
        Continue with Google
      </Button>
    </AuthLayout>
  );
}
