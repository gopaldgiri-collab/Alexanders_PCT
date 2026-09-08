import { Link } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { Logo } from "@/components/alexander/Logo";

export default function NotFound() {
  return (
    <div data-testid="not-found-page" className="grid min-h-screen place-items-center px-6">
      <div className="max-w-md text-left">
        <Logo />
        <p className="eyebrow mt-10 mb-3">404</p>
        <h1 className="display text-3xl text-slate-100">This place does not exist yet.</h1>
        <p className="mt-4 text-sm text-slate-400">The path you followed is not part of Alexander.</p>
        <Button asChild data-testid="not-found-home-button" className="mt-8 h-11 rounded-full bg-gold px-7 text-obsidian hover:bg-gold-light">
          <Link to="/">Return to the gates</Link>
        </Button>
      </div>
    </div>
  );
}
