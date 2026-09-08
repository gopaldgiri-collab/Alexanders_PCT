import { Logo } from "@/components/alexander/Logo";

export const AuthLayout = ({ eyebrow, title, subtitle, children, footer }) => (
  <div className="min-h-screen lg:grid lg:grid-cols-12">
    <aside className="relative hidden lg:col-span-5 lg:flex lg:flex-col lg:justify-between lg:border-r lg:border-white/[0.06] lg:p-12">
      <Logo />
      <div className="max-w-sm">
        <p className="eyebrow mb-4">Phase One · Foundation</p>
        <h2 className="display text-3xl leading-tight text-slate-100">
          A digital life, <span className="gold-text">anonymously yours</span>.
        </h2>
        <p className="mt-6 text-sm leading-relaxed text-slate-400">
          Every citizen receives an anonymous Alexander identity and a sovereign wallet.
          Your real name never enters the world.
        </p>
      </div>
      <p className="mono text-[10px] uppercase tracking-[0.28em] text-slate-600">
        Alexander_[LETTER]_[NUMBER]
      </p>
    </aside>

    <div className="flex min-h-screen flex-col justify-center px-5 py-12 sm:px-10 lg:col-span-7 lg:px-20">
      <div className="mb-10 lg:hidden">
        <Logo />
      </div>
      <div className="w-full max-w-md animate-rise">
        {eyebrow && <p className="eyebrow mb-3">{eyebrow}</p>}
        <h1 className="display text-3xl font-semibold text-slate-100 sm:text-4xl">{title}</h1>
        {subtitle && <p className="mt-3 text-sm text-slate-400">{subtitle}</p>}
        <div className="mt-8">{children}</div>
        {footer && <div className="mt-8 text-sm text-slate-400">{footer}</div>}
      </div>
    </div>
  </div>
);
