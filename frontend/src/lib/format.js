/** ALEX balances are exact integer strings from the server — never floats. */
export function formatAlex(balance) {
  if (balance === null || balance === undefined) return "—";
  const digits = String(balance).replace(/[^0-9]/g, "") || "0";
  return digits.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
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
