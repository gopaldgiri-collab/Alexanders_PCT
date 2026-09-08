import { Loader2, AlertTriangle, Inbox } from "lucide-react";
import { Logo } from "@/components/alexander/Logo";
import { Button } from "@/components/ui/button";

export const LoadingScreen = ({ message = "Preparing Alexander…" }) => (
  <div data-testid="loading-screen" className="grid min-h-screen place-items-center px-6">
    <div className="flex flex-col items-center gap-6 animate-rise">
      <Logo />
      <div className="flex items-center gap-3 text-sm text-slate-400">
        <Loader2 className="h-4 w-4 animate-spin text-gold" aria-hidden="true" />
        <span>{message}</span>
      </div>
    </div>
  </div>
);

export const InlineLoader = ({ label = "Loading…" }) => (
  <div data-testid="inline-loader" className="flex items-center gap-3 py-8 text-sm text-slate-400">
    <Loader2 className="h-4 w-4 animate-spin text-gold" aria-hidden="true" />
    <span>{label}</span>
  </div>
);

export const ErrorState = ({ title = "Something went wrong.", message, onRetry, testId = "error-state" }) => (
  <div data-testid={testId} className="glass-panel rounded-lg p-8">
    <AlertTriangle className="mb-4 h-5 w-5 text-amber-400" aria-hidden="true" />
    <h3 className="display text-lg text-slate-100">{title}</h3>
    {message && <p className="mt-2 text-sm text-slate-400">{message}</p>}
    {onRetry && (
      <Button data-testid="error-retry-button" onClick={onRetry} variant="outline" className="mt-6 border-gold/40 text-gold-light">
        Try again
      </Button>
    )}
  </div>
);

export const EmptyState = ({ title, message, icon: Icon = Inbox, testId = "empty-state" }) => (
  <div data-testid={testId} className="rounded-lg border border-dashed border-white/10 p-10 text-left">
    <Icon className="mb-4 h-5 w-5 text-slate-500" aria-hidden="true" />
    <p className="text-sm font-medium text-slate-300">{title}</p>
    {message && <p className="mt-1 text-sm text-slate-500">{message}</p>}
  </div>
);
