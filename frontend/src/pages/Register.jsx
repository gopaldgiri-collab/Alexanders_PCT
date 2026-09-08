import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AuthLayout } from "@/components/alexander/AuthLayout";
import { FormError } from "@/components/alexander/FormError";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAuth } from "@/context/AuthContext";
import { apiMessage } from "@/lib/api";

export default function Register() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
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
      await register(email, password);
      navigate("/onboarding", { replace: true });
    } catch (err) {
      setError(apiMessage(err, "We could not create your account. Please try again."));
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
      eyebrow="Citizenship application"
      title="Create your account."
      subtitle="Your email is private. Alexander will issue your anonymous public identity next."
      footer={
        <>
          Already a citizen?{" "}
          <Link to="/login" data-testid="register-to-login-link" className="text-gold-light hover:underline">
            Sign in
          </Link>
        </>
      }
    >
      <form onSubmit={submit} className="space-y-5" noValidate>
        <div className="space-y-2">
          <Label htmlFor="email" className="text-xs uppercase tracking-[0.18em] text-slate-400">Email</Label>
          <Input id="email" type="email" required autoComplete="email" data-testid="register-email-input"
            value={email} onChange={(e) => setEmail(e.target.value)}
            className="h-11 border-white/10 bg-white/[0.03] text-slate-100" />
        </div>
        <div className="space-y-2">
          <Label htmlFor="password" className="text-xs uppercase tracking-[0.18em] text-slate-400">Password</Label>
          <Input id="password" type="password" required autoComplete="new-password" data-testid="register-password-input"
            value={password} onChange={(e) => setPassword(e.target.value)}
            className="h-11 border-white/10 bg-white/[0.03] text-slate-100" />
          <p className="text-xs text-slate-500">At least 8 characters, with upper and lower case letters and a number.</p>
        </div>
        <div className="space-y-2">
          <Label htmlFor="confirm" className="text-xs uppercase tracking-[0.18em] text-slate-400">Confirm password</Label>
          <Input id="confirm" type="password" required autoComplete="new-password" data-testid="register-confirm-input"
            value={confirm} onChange={(e) => setConfirm(e.target.value)}
            className="h-11 border-white/10 bg-white/[0.03] text-slate-100" />
        </div>
        <FormError message={error} testId="register-error" />
        <Button type="submit" disabled={busy} data-testid="register-submit-button"
          className="h-11 w-full rounded-full bg-gold text-obsidian hover:bg-gold-light active:scale-95">
          {busy ? "Creating account…" : "Create account"}
        </Button>
      </form>

      <div className="my-6 flex items-center gap-4">
        <span className="h-px flex-1 bg-white/10" />
        <span className="mono text-[10px] uppercase tracking-[0.24em] text-slate-600">or</span>
        <span className="h-px flex-1 bg-white/10" />
      </div>

      <Button variant="outline" onClick={googleLogin} data-testid="register-google-button"
        className="h-11 w-full rounded-full border-white/15 bg-transparent text-slate-200 hover:border-gold/40 hover:text-gold-light">
        Continue with Google
      </Button>
    </AuthLayout>
  );
}
