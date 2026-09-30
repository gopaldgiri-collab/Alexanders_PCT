import { UserPlus } from "lucide-react";
import { ErrorState, InlineLoader } from "@/components/alexander/States";
import { recordInviteShare, ShareButtons, useMyInvite } from "@/components/people/InviteCard";

const STAT_LABELS = [
  ["opened", "Opened your link"],
  ["signup_started", "Started signing up"],
  ["signup_completed", "Created an account"],
  ["onboarded", "Finished onboarding"],
];

export default function Invite() {
  const { invite, url, error } = useMyInvite();
  return (
    <div data-testid="invite-page" className="mx-auto max-w-xl space-y-6">
      <header>
        <p className="eyebrow flex items-center gap-2"><UserPlus className="h-4 w-4" /> Invite friends</p>
        <h1 className="display mt-2 text-3xl text-slate-100">Your personal invite link</h1>
        <p className="mt-2 text-sm text-slate-400">Share it with friends you'd like to meet here. When they open it, they'll see you invited them to Alexanders.life.</p>
      </header>
      {error && <ErrorState message={error} />}
      {!invite && !error && <InlineLoader />}
      {invite && (
        <>
          <section className="rounded-3xl border border-gold/30 bg-[#ffffff] p-5">
            <p className="text-[12px] font-semibold uppercase tracking-[0.16em] text-slate-500">Your link</p>
            <p className="mt-2 break-all rounded-2xl bg-[#faf7f1] px-4 py-3 text-base font-semibold text-slate-100" data-testid="invite-link">{url}</p>
            <ShareButtons url={url} testId="invite" className="mt-4" onShare={recordInviteShare} />
          </section>
          <section className="grid grid-cols-2 gap-3" data-testid="invite-stats">
            {STAT_LABELS.map(([k, label]) => (
              <div key={k} className="rounded-3xl bg-[#ffffff] p-4">
                <p className="display text-3xl text-slate-100" data-testid={`invite-stat-${k}`}>{invite.stats[k]}</p>
                <p className="mt-1 text-[12px] text-slate-500">{label}</p>
              </div>
            ))}
          </section>
          <p className="text-[12px] text-slate-500">{invite.note}</p>
        </>
      )}
    </div>
  );
}
