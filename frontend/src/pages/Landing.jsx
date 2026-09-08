import { Link } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import { Logo } from "@/components/alexander/Logo";
import { Button } from "@/components/ui/button";
import { COMING_SOON } from "@/constants/navigation";

export default function Landing() {
  return (
    <div className="min-h-screen">
      <header className="mx-auto flex max-w-7xl items-center justify-between px-4 py-6 sm:px-6 lg:px-12">
        <Logo />
        <div className="flex items-center gap-3">
          <Button asChild variant="ghost" data-testid="landing-login-button" className="text-slate-300 hover:text-slate-100">
            <Link to="/login">Log in</Link>
          </Button>
          <Button asChild data-testid="landing-register-button" className="rounded-full bg-gold text-obsidian hover:bg-gold-light active:scale-95">
            <Link to="/register">Enter Alexander</Link>
          </Button>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-12">
        <section className="grid grid-cols-1 gap-14 py-16 lg:grid-cols-12 lg:py-24">
          <div className="lg:col-span-7 animate-rise">
            <p className="eyebrow mb-6">Phase One · Identity &amp; Foundation</p>
            <h1 className="display text-4xl font-semibold leading-[1.05] text-slate-100 sm:text-5xl lg:text-6xl">
              Begin a second life
              <br />
              <span className="gold-text">under a name you choose never to reveal.</span>
            </h1>
            <p className="mt-8 max-w-xl text-base leading-relaxed text-slate-400">
              Alexander issues every citizen an anonymous identity, a sovereign wallet and a place in a world
              still being built. Phase One opens the gates: identity, avatar and your first
              <span className="mono text-gold-light"> 1,000,000 ALEX</span>.
            </p>
            <div className="mt-10 flex flex-wrap items-center gap-4">
              <Button asChild size="lg" data-testid="landing-hero-cta" className="group rounded-full bg-gold px-8 text-obsidian hover:bg-gold-light active:scale-95">
                <Link to="/register">
                  Claim your identity
                  <ArrowRight className="ml-2 h-4 w-4 transition-transform group-hover:translate-x-1" />
                </Link>
              </Button>
              <Link to="/login" data-testid="landing-secondary-login" className="text-sm uppercase tracking-[0.2em] text-slate-400 transition-colors hover:text-gold-light">
                Already a citizen
              </Link>
            </div>
          </div>

          <div className="lg:col-span-5">
            <div className="glass-panel rounded-lg p-8">
              <p className="eyebrow mb-6">Your identity preview</p>
              <p className="mono text-2xl text-gold-light">Alexander_G_21</p>
              <div className="gold-rule my-6" />
              <dl className="space-y-4 text-sm">
                <div className="flex items-center justify-between">
                  <dt className="text-slate-500">Wallet</dt>
                  <dd className="mono text-slate-200">1,000,000 ALEX</dd>
                </div>
                <div className="flex items-center justify-between">
                  <dt className="text-slate-500">Real name</dt>
                  <dd className="text-slate-200">Never published</dd>
                </div>
                <div className="flex items-center justify-between">
                  <dt className="text-slate-500">Identity</dt>
                  <dd className="text-slate-200">Permanent</dd>
                </div>
              </dl>
            </div>
          </div>
        </section>

        <section className="border-t border-white/[0.06] py-16">
          <p className="eyebrow mb-8">The world ahead</p>
          <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {COMING_SOON.map((m) => (
              <div key={m.id} className="rounded-lg border border-white/[0.06] p-6">
                <div className="mb-4 flex items-center justify-between">
                  <h3 className="display text-base text-slate-200">{m.label}</h3>
                  <span className="mono text-[10px] uppercase tracking-[0.2em] text-gold/60">{m.badge}</span>
                </div>
                <p className="text-sm text-slate-500">{m.description}</p>
              </div>
            ))}
          </div>
        </section>
      </main>

      <footer className="mx-auto max-w-7xl px-4 pb-12 sm:px-6 lg:px-12">
        <div className="gold-rule mb-4" />
        <p className="text-[11px] uppercase tracking-[0.22em] text-slate-600">Alexander · Phase 1 Foundation</p>
      </footer>
    </div>
  );
}
