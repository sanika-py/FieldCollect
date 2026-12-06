const group = (digits) => {
  if (digits.length <= 3) return digits;
  let head = digits.slice(0, -3);
  const parts = [];
  while (head.length > 2) {
    parts.unshift(head.slice(-2));
    head = head.slice(0, -2);
  }
  if (head) parts.unshift(head);
  return `${parts.join(",")},${digits.slice(-3)}`;
};

export function formatPaise(paise) {
  if (!Number.isInteger(paise)) return "—";
  const abs = Math.abs(paise);
  const rupees = (abs - (abs % 100)) / 100;
  return `${paise < 0 ? "-" : ""}₹${group(String(rupees))}.${String(abs % 100).padStart(2, "0")}`;
}

const DATE = new Intl.DateTimeFormat("en-IN", { day: "2-digit", month: "short", year: "numeric", timeZone: "Asia/Kolkata" });
const DATE_TIME = new Intl.DateTimeFormat("en-IN", { day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit", hour12: false, timeZone: "Asia/Kolkata" });

export const formatDate = (value) => (value ? DATE.format(new Date(/^\d{4}-\d{2}-\d{2}$/.test(value) ? `${value}T12:00:00Z` : value)) : "—");
export const formatDateTime = (value) => (value ? `${DATE_TIME.format(new Date(value))} IST` : "—");
