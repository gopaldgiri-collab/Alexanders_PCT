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
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/select";
import { api, apiMessage } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { formatDateTime } from "@/lib/format";
import { toast } from "sonner";

const PRIVACY_FIELDS = [
  { key: "profile_public", label: "Public profile", hint: "Allow others to view your Alexander profile." },
  { key: "show_balance_publicly", label: "Show ALEX balance publicly", hint: "Off by default." },
  { key: "show_join_date", label: "Show citizen since date", hint: "Display your profile creation date." },
];

const SOCIAL_TOGGLES = [
  { key: "discoverable", label: "Appear in Discover", hint: "Let people find you in Discover, recommendations and search." },
  { key: "show_age", label: "Show my age", hint: "Your date of birth is never shown — only your age." },
  { key: "show_location", label: "Show my general location", hint: "City and country only. Precise location is never shared." },
  { key: "show_experiences", label: "Show the experiences I host", hint: "Public experiences appear on your profile and in Experiences." },
  { key: "record_profile_views", label: "Let people know I viewed their profile", hint: "Views are always anonymous — people only see “someone viewed your profile”." },
  { key: "show_current_city", label: "Show my current city", hint: "Still governed by your world location privacy." },
  { key: "show_online_status", label: "Show my digital presence", hint: "Online, recently active or hidden." },
  { key: "show_asset_showcase", label: "Show my featured holdings", hint: "Only assets you explicitly feature are ever shown." },
  { key: "show_badges", label: "Show my badges", hint: "Badges are awarded by Alexander." },
  { key: "show_visited_locations", label: "Show places I have visited", hint: "Private by default." },
  { key: "show_activity", label: "Share my activity", hint: "Lets connections follow your digital journey." },
  { key: "show_connection_counts", label: "Show connection counts", hint: "Followers and connections on your profile." },
];

const SOCIAL_CHOICES = [
  {
    key: "profile_visibility",
    label: "Profile visibility",
    hint: "Limited shares your digital life with connections only.",
    options: [
      { value: "PUBLIC", label: "Public" },
      { value: "LIMITED", label: "Limited" },
      { value: "PRIVATE", label: "Private" },
    ],
  },
  {
    key: "allow_messages_from",
    label: "Who can message me",
    hint: "Connections and dating matches by default.",
    options: [
      { value: "ANYONE", label: "Anyone" },
      { value: "CONNECTIONS_ONLY", label: "Connections only" },
      { value: "NOBODY", label: "Nobody" },
    ],
  },
  {
    key: "allow_connection_requests",
    label: "Who can request a connection",
    hint: "Controls incoming connection requests.",
    options: [
      { value: "ANYONE", label: "Anyone" },
      { value: "CONNECTIONS_OF_CONNECTIONS", label: "Connections of connections" },
      { value: "NOBODY", label: "Nobody" },
    ],
  },
  {
    key: "allow_experience_invites_from",
    label: "Who can invite me to experiences",
    hint: "Connections and matches by default.",
    options: [
      { value: "ANYONE", label: "Anyone" },
      { value: "CONNECTIONS_ONLY", label: "Connections & matches" },
      { value: "NOBODY", label: "Nobody" },
    ],
  },
];

export default function Settings() {
  const { session, logout } = useAuth();
  const navigate = useNavigate();
  const [privacy, setPrivacy] = useState(null);
  const [blocks, setBlocks] = useState([]);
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
    (async () => {
      try {
        const { data } = await api.get("/social/blocks");
        setBlocks(data.items || []);
      } catch {
        setBlocks([]);
      }
    })();
  }, []);

  const unblock = async (alexanderId) => {
    try {
      await api.delete(`/social/blocks/${alexanderId}`);
      setBlocks((current) => current.filter((entry) => entry.alexander_id !== alexanderId));
      toast.success("Unblocked.");
    } catch (err) {
      toast.error(apiMessage(err));
    }
  };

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

          <Panel testId="settings-social-privacy-card">
            <PanelHeading eyebrow="Digital society" title="Social privacy"
              description="Alexander is privacy-first: sensitive information stays private until you choose to share it." />
            {loading || !privacy ? (
              <InlineLoader label="Loading social privacy…" />
            ) : (
              <div className="space-y-6">
                {SOCIAL_CHOICES.map((field) => (
                  <div key={field.key} className="space-y-2 border-b border-white/5 pb-5">
                    <Label className="text-sm text-slate-200">{field.label}</Label>
                    <p className="text-xs text-slate-500">{field.hint}</p>
                    <Select value={privacy[field.key] || field.options[0].value}
                      onValueChange={(value) => togglePrivacy(field.key, value)}>
                      <SelectTrigger data-testid={`settings-select-${field.key}`}
                        className="h-11 border-white/10 bg-white/[0.03] text-slate-100">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent className="border-white/10 bg-[rgba(15,15,20,0.98)] text-slate-200">
                        {field.options.map((option) => (
                          <SelectItem key={option.value} value={option.value}
                            data-testid={`settings-option-${field.key}-${option.value}`}>
                            {option.label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                ))}

                {SOCIAL_TOGGLES.map((field) => (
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

          <Panel testId="settings-blocked-card">
            <PanelHeading eyebrow="Restrictions" title="Blocked citizens"
              description="Blocked citizens cannot message you or interact with your profile." />
            {blocks.length ? (
              <ul className="space-y-3" data-testid="settings-blocked-list">
                {blocks.map((entry) => (
                  <li key={entry.alexander_id}
                    className="flex items-center justify-between gap-4 border-b border-white/5 pb-3">
                    <span className="mono text-xs text-slate-300">{entry.alexander_id}</span>
                    <button type="button" onClick={() => unblock(entry.alexander_id)}
                      data-testid={`settings-unblock-${entry.alexander_id}`}
                      className="mono rounded-full border border-white/10 px-4 py-1.5 text-[10px] uppercase tracking-[0.16em] text-slate-400 hover:border-gold/30 hover:text-gold-light">
                      Unblock
                    </button>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-slate-500" data-testid="settings-blocked-empty">
                You have not blocked any citizens.
              </p>
            )}
          </Panel>
        </div>
      </div>
    </div>
  );
}
