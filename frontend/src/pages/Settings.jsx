import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { LogOut } from "lucide-react";
import { Panel, PanelHeading, FieldRow } from "@/components/alexander/Panel";
import { FormError } from "@/components/alexander/FormError";
import { InlineLoader } from "@/components/alexander/States";
import { StatusBadge } from "@/components/alexander/StatusBadge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { api, apiMessage } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { formatDateTime } from "@/lib/format";
import { toast } from "sonner";

const PRIVACY_FIELDS = [
  { key: "profile_public", label: "Public profile", hint: "Allow others to view your Alexander profile." },
  { key: "show_balance_publicly", label: "Show ALEX balance publicly", hint: "Off by default." },
  { key: "show_join_date", label: "Show citizen since date", hint: "Display your profile creation date." },
];

export default function Settings() {
  const { session, logout } = useAuth();
  const navigate = useNavigate();
  const [privacy, setPrivacy] = useState(null);
  const [loading, setLoading] = useState(true);
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const { data } = await api.get("/settings");
        setPrivacy(data.privacy);
      } catch (err) {
        setError(apiMessage(err));
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const togglePrivacy = async (key, value) => {
    const nextPrivacy = { ...privacy, [key]: value };
    setPrivacy(nextPrivacy);
    try {
      await api.put("/settings", { [key]: value });
      toast.success("Privacy settings saved.");
    } catch (err) {
      setPrivacy(privacy);
      toast.error(apiMessage(err));
    }
  };

  const changePassword = async (event) => {
    event.preventDefault();
    setError("");
    if (next !== confirm) {
      setError("New passwords do not match.");
      return;
    }
    setBusy(true);
    try {
      await api.post("/auth/change-password", { current_password: current, new_password: next });
      setCurrent(""); setNext(""); setConfirm("");
      toast.success("Password changed. Other sessions signed out.");
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  const account = session?.account;
  const hasPassword = account?.auth_providers?.includes("PASSWORD");

  return (
    <div data-testid="settings-page" className="space-y-8">
      <div>
        <p className="eyebrow mb-3">Private account</p>
        <h1 className="display text-3xl text-slate-100 sm:text-4xl">Settings</h1>
      </div>

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-2">
        <Panel testId="settings-account-card">
          <PanelHeading eyebrow="Account" title="Account information"
            description="These details stay private and never appear on your public profile." />
          <dl>
            <FieldRow label="Email" value={account?.email || "—"} testId="settings-email" />
            <FieldRow label="Sign-in methods" value={(account?.auth_providers || []).join(" · ")} testId="settings-providers" />
            <FieldRow label="Role" value={account?.role} testId="settings-role" />
            <FieldRow label="Status" value={<StatusBadge status={account?.status} testId="settings-status-badge" />} testId="settings-status" />
            <FieldRow label="Created" value={formatDateTime(account?.created_at)} testId="settings-created" />
            <FieldRow label="Last login" value={formatDateTime(account?.last_login_at)} testId="settings-last-login" />
          </dl>
          <Button onClick={handleLogout} variant="outline" data-testid="settings-logout-button"
            className="mt-6 h-11 rounded-full border-rose-400/30 bg-transparent text-rose-200 hover:border-rose-400/60 hover:text-rose-100">
            <LogOut className="mr-2 h-4 w-4" /> Log out
          </Button>
        </Panel>

        <div className="space-y-8">
          <Panel testId="settings-password-card">
            <PanelHeading eyebrow="Security" title="Change password"
              description="Changing your password signs out every other session." />
            {hasPassword ? (
              <form onSubmit={changePassword} className="space-y-5">
                <div className="space-y-2">
                  <Label htmlFor="current" className="text-xs uppercase tracking-[0.18em] text-slate-400">Current password</Label>
                  <Input id="current" type="password" required autoComplete="current-password" data-testid="settings-current-password"
                    value={current} onChange={(e) => setCurrent(e.target.value)}
                    className="h-11 border-white/10 bg-white/[0.03] text-slate-100" />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="next" className="text-xs uppercase tracking-[0.18em] text-slate-400">New password</Label>
                  <Input id="next" type="password" required autoComplete="new-password" data-testid="settings-new-password"
                    value={next} onChange={(e) => setNext(e.target.value)}
                    className="h-11 border-white/10 bg-white/[0.03] text-slate-100" />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="confirm-password" className="text-xs uppercase tracking-[0.18em] text-slate-400">Confirm new password</Label>
                  <Input id="confirm-password" type="password" required autoComplete="new-password" data-testid="settings-confirm-password"
                    value={confirm} onChange={(e) => setConfirm(e.target.value)}
                    className="h-11 border-white/10 bg-white/[0.03] text-slate-100" />
                </div>
                <FormError message={error} testId="settings-password-error" />
                <Button type="submit" disabled={busy} data-testid="settings-change-password-button"
                  className="h-11 rounded-full bg-gold px-7 text-obsidian hover:bg-gold-light active:scale-95">
                  {busy ? "Updating…" : "Change password"}
                </Button>
              </form>
            ) : (
              <p className="text-sm text-slate-400" data-testid="settings-no-password">
                This account signs in with Google, so there is no password to change.
              </p>
            )}
          </Panel>

          <Panel testId="settings-privacy-card">
            <PanelHeading eyebrow="Privacy" title="Privacy" description="Foundation controls for Phase 1." />
            {loading || !privacy ? (
              <InlineLoader label="Loading privacy settings…" />
            ) : (
              <div className="space-y-5">
                {PRIVACY_FIELDS.map((field) => (
                  <div key={field.key} className="flex items-start justify-between gap-6 border-b border-white/5 pb-4">
                    <div>
                      <Label htmlFor={field.key} className="text-sm text-slate-200">{field.label}</Label>
                      <p className="mt-1 text-xs text-slate-500">{field.hint}</p>
                    </div>
                    <Switch id={field.key} data-testid={`settings-toggle-${field.key}`}
                      checked={Boolean(privacy[field.key])}
                      onCheckedChange={(value) => togglePrivacy(field.key, value)} />
                  </div>
                ))}
              </div>
            )}
          </Panel>
        </div>
      </div>
    </div>
  );
}
