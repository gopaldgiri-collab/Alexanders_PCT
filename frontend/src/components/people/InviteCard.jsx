import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Check, Copy, MessageCircle, Share2, UserPlus } from "lucide-react";
import { toast } from "sonner";
import { api, apiMessage } from "@/lib/api";
import { canNativeShare, copyText, nativeShare, whatsappUrl } from "@/lib/invite";
import { cn } from "@/lib/utils";

export const INVITE_TEXT = "Join me on Alexanders.life — meet people, make friends, find someone special and explore your world.";

/** Share buttons: native share (mobile), WhatsApp, copy. No SDKs. */
export const ShareButtons = ({ url, title = "Alexanders.life", text = INVITE_TEXT, testId = "share", className }) => {
  const [copied, setCopied] = useState(false);
  const [native, setNative] = useState(false);
  useEffect(() => setNative(canNativeShare()), []);
  const copy = async () => {
    if (await copyText(url)) { setCopied(true); toast.success("Link copied."); setTimeout(() => setCopied(false), 2000); }
    else toast.message(url);
  };
  const share = async () => { if (!(await nativeShare({ url, title, text }))) copy(); };
  const btn = "inline-flex min-h-[48px] flex-1 items-center justify-center gap-2 rounded-full px-5 text-sm font-semibold transition active:scale-[0.98]";
  return (
    <div className={cn("flex flex-col gap-2 sm:flex-row", className)} data-testid={`${testId}-buttons`}>
      {native && (
        <button type="button" onClick={share} className={cn(btn, "bg-gold text-obsidian")} data-testid={`${testId}-native`}><Share2 className="h-4 w-4" /> Share</button>
      )}
      <a href={whatsappUrl(`${text} ${url}`)} target="_blank" rel="noopener noreferrer" className={cn(btn, "bg-[#25D366] text-[#ffffff]")} data-testid={`${testId}-whatsapp`}>
        <MessageCircle className="h-4 w-4" /> WhatsApp
      </a>
      <button type="button" onClick={copy} className={cn(btn, native ? "border border-[#1a1509]/10 bg-[#ffffff] text-slate-200" : "bg-gold text-obsidian")} data-testid={`${testId}-copy`}>
        {copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />} {copied ? "Copied" : "Copy link"}
      </button>
    </div>
  );
};

export function useMyInvite() {
  const [invite, setInvite] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => {
    api.get("/invites/me").then(({ data }) => setInvite(data)).catch((err) => setError(apiMessage(err)));
  }, []);
  const url = invite ? `${window.location.origin}${invite.path}` : "";
  return { invite, url, error };
}

/** Compact card for Home. */
export const InviteCard = ({ className }) => {
  const { invite, url } = useMyInvite();
  if (!invite) return null;
  return (
    <section data-testid="invite-card" className={cn("rounded-3xl border border-gold/30 bg-gradient-to-br from-[#f7f0e0] to-[#ffffff] p-5", className)}>
      <p className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.18em] text-gold-deep"><UserPlus className="h-4 w-4" /> Invite friends</p>
      <p className="display mt-2 text-lg text-slate-100">Bring your people to Alexanders.life.</p>
      <p className="mt-1 break-all rounded-xl bg-[#ffffff] px-3 py-2 text-[12px] text-slate-400" data-testid="invite-card-link">{url}</p>
      <ShareButtons url={url} testId="invite-card" className="mt-3" />
      <Link to="/invite" className="mt-3 inline-block text-[12px] font-semibold text-gold-deep" data-testid="invite-card-more">See how many people opened your link →</Link>
    </section>
  );
};
