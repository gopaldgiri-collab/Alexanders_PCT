import React, { useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Compass, Handshake, Heart, ShieldCheck } from "lucide-react";
import { Logo } from "@/components/alexander/Logo";
import { useAuth } from "@/context/AuthContext";
import { api } from "@/lib/api";
import { normalizeCode, storeInvite, trackInvite } from "@/lib/invite";
import { useSeo } from "@/lib/seo";
import { PEOPLE_IMAGES } from "@/constants/people";

/** /join/<code> — a simple, mobile-first invite landing. Never indexed. */
export default function Join() {
  const { code: raw } = useParams();
  const code = normalizeCode(raw);
  const { session } = useAuth();
  const [invite, setInvite] = useState(null);
  const seo = useMemo(() => ({
    title: "You've been invited to Alexanders.life",
    description: "Meet people. Make friends. Find someone special. Explore your world.",
    path: `/join/${code}`, robots: "noindex, nofollow", image: PEOPLE_IMAGES.friends,
  }), [code]);
  useSeo(seo);

  useEffect(() => {
    api.get(`/public/invites/${code}`).then(({ data }) => {
      setInvite(data);
      if (data.valid && !session) { storeInvite(data.code); trackInvite(data.code, "OPENED"); }
    }).catch(() => setInvite({ valid: false }));
  }, [code, session]);

  const joinTo = invite?.valid ? `/register?invite=${invite.code}` : "/register";
  const inviter = invite?.inviter?.alexander_id;

  return (
    <div data-testid="join-page" className="relative flex min-h-[100dvh] flex-col bg-canvas">
      <div className="absolute inset-x-0 top-0 h-[46dvh] overflow-hidden">
        <img src={PEOPLE_IMAGES.friends} alt="Friends meeting" className="h-full w-full object-cover" />
        <div className="absolute inset-0 bg-gradient-to-b from-[rgba(20,14,4,0.25)] via-[rgba(250,247,241,0.2)] to-[#faf7f1]" />
      </div>
      <header className="relative z-10 flex items-center justify-between px-5 pt-5">
        <Logo />
        {!session && <Link to="/login" className="rounded-full bg-[#ffffff]/90 px-4 py-2 text-sm font-semibold text-slate-200" data-testid="join-login">Sign in</Link>}
      </header>
      <main className="relative z-10 mx-auto mt-[26dvh] flex w-full max-w-md flex-1 flex-col px-5 pb-[max(1.5rem,env(safe-area-inset-bottom))]">
        <div className="rounded-[2rem] bg-[#ffffff] p-6 shadow-[0_30px_60px_-40px_rgba(26,21,9,0.5)]">
          <p className="text-[11px] font-semibold uppercase tracking-[0.22em] text-gold-deep" data-testid="join-eyebrow">Personal invitation</p>
          <h1 className="display mt-3 text-[2rem] leading-[1.05] text-slate-100" data-testid="join-title">You've been invited to Alexanders.life</h1>
          {inviter && <p className="mt-3 text-base font-semibold text-slate-200" data-testid="join-inviter"><span className="text-gold-deep">{inviter}</span> invited you to join Alexanders.life.</p>}
          <p className="mt-3 text-base leading-relaxed text-slate-400">Meet people. Make friends. Find someone special. Explore your world.</p>
          <div className="mt-5 grid grid-cols-3 gap-2 text-center text-[12px] font-semibold text-slate-300">
            <span className="rounded-2xl bg-discover-pale px-2 py-3"><Compass className="mx-auto mb-1 h-5 w-5 text-discover-deep" />Meet</span>
            <span className="rounded-2xl bg-connect-pale px-2 py-3"><Handshake className="mx-auto mb-1 h-5 w-5 text-connect-deep" />Friends</span>
            <span className="rounded-2xl bg-date-pale px-2 py-3"><Heart className="mx-auto mb-1 h-5 w-5 text-date-deep" />Date</span>
          </div>
          {session ? (
            <Link to="/dashboard" className="mt-6 flex min-h-[56px] w-full items-center justify-center rounded-full bg-gold text-base font-semibold text-obsidian" data-testid="join-go-home">You're already a member — go to Home</Link>
          ) : (
            <Link to={joinTo} className="mt-6 flex min-h-[56px] w-full items-center justify-center rounded-full bg-gold text-base font-semibold text-obsidian active:scale-[0.98]" data-testid="join-cta">Join Alexanders</Link>
          )}
          <p className="mt-4 flex items-center justify-center gap-1.5 text-[12px] text-slate-500"><ShieldCheck className="h-4 w-4 text-gold-deep" />Free · 18+ · Your private details stay private</p>
        </div>
        <Link to="/" className="mt-5 text-center text-sm font-semibold text-gold-deep" data-testid="join-learn-more">What is Alexanders.life?</Link>
      </main>
    </div>
  );
}
