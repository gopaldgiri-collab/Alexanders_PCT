/** ALEX balances are exact integer strings from the server — never floats. */
export function formatAlex(balance) {
  if (balance === null || balance === undefined) return "—";
  const text = String(balance);
  const sign = text.trim().startsWith("-") ? "-" : text.trim().startsWith("+") ? "+" : "";
  const digits = text.replace(/[^0-9]/g, "") || "0";
  return sign + digits.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
}

const UNITS = [
  { value: 1000000000000000n, suffix: "Q" },
  { value: 1000000000000n, suffix: "T" },
  { value: 1000000000n, suffix: "B" },
  { value: 1000000n, suffix: "M" },
];

/** Presentation only — the exact value always comes from the backend. */
export function formatAlexCompact(balance) {
  if (balance === null || balance === undefined) return "—";
  const digits = String(balance).replace(/[^0-9]/g, "");
  if (!digits) return "0";
  const value = BigInt(digits);
  for (const unit of UNITS) {
    if (value >= unit.value) {
      const whole = value / unit.value;
      const remainder = ((value % unit.value) * 10n) / unit.value;
      return `${whole}${remainder > 0n ? `.${remainder}` : ""}${unit.suffix}`;
    }
  }
  return formatAlex(digits);
}

export function formatDate(iso) {
  if (!iso) return "—";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleDateString(undefined, { year: "numeric", month: "long", day: "numeric" });
}

export function formatDateTime(iso) {
  if (!iso) return "—";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleString();
}

/** Compact relative time for social timelines. */
export function formatRelative(iso) {
  if (!iso) return "—";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "—";
  const seconds = Math.floor((Date.now() - date.getTime()) / 1000);
  if (seconds < 45) return "Just now";
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`;
  if (seconds < 86400) return `${Math.floor(seconds / 3600)}h ago`;
  if (seconds < 604800) return `${Math.floor(seconds / 86400)}d ago`;
  return formatDate(iso);
}

/** "2026" — used for the "Member since" line on public profiles. */
export function formatYear(iso) {
  if (!iso) return "—";
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? "—" : String(date.getFullYear());
}
