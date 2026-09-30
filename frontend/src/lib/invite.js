/**
 * Personal invite helpers (growth measurement only — no rewards).
 * The invite code is stored locally between /join/<code> and sign-up so the
 * new account can be attributed once. A random visitor token de-duplicates
 * "opened" / "signup started" counts; it contains no personal data.
 */
import { api } from "@/lib/api";

const CODE_KEY = "alx_invite_code";
const VISITOR_KEY = "alx_visitor";
const CODE_RE = /^[A-Z0-9]{6,16}$/;

const safe = (fn, fallback = null) => { try { return fn(); } catch { return fallback; } };

export function visitorId() {
  return safe(() => {
    let v = localStorage.getItem(VISITOR_KEY);
    if (!v) {
      v = (crypto?.randomUUID?.() || `${Date.now()}${Math.random().toString(36).slice(2)}`).replace(/[^A-Za-z0-9]/g, "").slice(0, 32);
      localStorage.setItem(VISITOR_KEY, v);
    }
    return v;
  }, "anonymousvisitor");
}

export const normalizeCode = (code) => String(code || "").trim().toUpperCase();

export function storeInvite(code) {
  const c = normalizeCode(code);
  if (CODE_RE.test(c)) safe(() => localStorage.setItem(CODE_KEY, c));
  return c;
}
export const storedInvite = () => safe(() => localStorage.getItem(CODE_KEY));
export const clearInvite = () => safe(() => localStorage.removeItem(CODE_KEY));

/** Record an anonymous invite event once per browser session. */
export function trackInvite(code, event) {
  const c = normalizeCode(code);
  if (!CODE_RE.test(c)) return;
  const flag = `alx_inv_${event}_${c}`;
  if (safe(() => sessionStorage.getItem(flag))) return;
  safe(() => sessionStorage.setItem(flag, "1"));
  api.post(`/public/invites/${c}/${event === "OPENED" ? "open" : "signup-started"}`, { visitor: visitorId() }).catch(() => {});
}

/** After any sign-up (password or Google): attribute the new account once. */
export async function claimPendingInvite() {
  const c = storedInvite();
  if (!c) return;
  try { await api.post("/invites/claim", { code: c }); } catch { /* never block sign-up */ }
  clearInvite();
}

/* ------------------------------- Sharing ------------------------------- */

export const canNativeShare = () => typeof navigator !== "undefined" && typeof navigator.share === "function";

export async function nativeShare({ url, title, text }) {
  if (!canNativeShare()) return false;
  try { await navigator.share({ url, title, text }); return true; } catch { return false; }
}

export async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    const ta = document.createElement("textarea");
    ta.value = text; ta.setAttribute("readonly", ""); ta.style.position = "fixed"; ta.style.opacity = "0";
    document.body.appendChild(ta); ta.select();
    const ok = safe(() => document.execCommand("copy"), false);
    document.body.removeChild(ta);
    return ok;
  }
}

export const whatsappUrl = (text) => `https://wa.me/?text=${encodeURIComponent(text)}`;
