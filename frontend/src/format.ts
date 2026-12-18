/** How the screens write money and dates, in Spanish. Money stays text: it is never a float. */

const MONTHS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];

// Nicaragua has kept UTC-6 all year since 2006, like the API (decision 015).
const MANAGUA_OFFSET_MS = -6 * 60 * 60 * 1000;

function groupThousands(amount: string): string {
  const [whole = "0", cents] = amount.split(".");
  const negative = whole.startsWith("-");
  const digits = negative ? whole.slice(1) : whole;
  const grouped = digits.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  return `${negative ? "-" : ""}${grouped}${cents === undefined ? "" : `.${cents}`}`;
}

/** "1234.50" → "$1,234.50" */
export function usd(amount: string): string {
  return `$${groupThousands(amount)}`;
}

/** "6500.00" → "C$6,500.00" */
export function nio(amount: string): string {
  return `C$${groupThousands(amount)}`;
}

/** A Managua date from the API, "2026-12-16" → "16 dic 2026" */
export function day(isoDate: string): string {
  const [year = 0, month = 1, dayOfMonth = 1] = isoDate.split("-").map(Number);
  return `${dayOfMonth} ${MONTHS[month - 1]} ${year}`;
}

/** A UTC time from the API, shown in Managua time: "16 dic 2026, 8:05 a. m." */
export function moment(isoDateTime: string): string {
  const managua = new Date(new Date(isoDateTime).getTime() + MANAGUA_OFFSET_MS);
  const hours = managua.getUTCHours();
  const minutes = String(managua.getUTCMinutes()).padStart(2, "0");
  const clock = `${hours % 12 === 0 ? 12 : hours % 12}:${minutes} ${hours < 12 ? "a. m." : "p. m."}`;
  const date = `${managua.getUTCDate()} ${MONTHS[managua.getUTCMonth()]} ${managua.getUTCFullYear()}`;
  return `${date}, ${clock}`;
}

/** Today in Managua as "2026-12-17", for date fields: a sale or purchase is never later. */
export function todayInManagua(now: Date = new Date()): string {
  return new Date(now.getTime() + MANAGUA_OFFSET_MS).toISOString().slice(0, 10);
}

/** Only https links are kept (design.md, security risks). Anything else gives no link. */
export function safeUrl(url: string): string | null {
  return url.startsWith("https://") ? url : null;
}
