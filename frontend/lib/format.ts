// Display helpers. Money arrives as integer paise and only becomes ₹ here.

const RUPEES = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  maximumFractionDigits: 0,
});

// 123456 paise → "₹1,235". Rounded to whole rupees for display only.
export function formatRupees(paise: number): string {
  return RUPEES.format(Math.round(paise / 100));
}

// The ₹1000 per-order cap (Swiggy Builders Club v1), in paise. The backend enforces it;
// this is only for drawing the bar.
export const ORDER_CAP_PAISE = 1000_00;

const DATE_TIME = new Intl.DateTimeFormat("en-IN", {
  weekday: "short",
  day: "numeric",
  month: "short",
  hour: "numeric",
  minute: "2-digit",
});

const DAY = new Intl.DateTimeFormat("en-IN", { day: "numeric", month: "short" });

// "Sat, 12 Dec, 7:30 pm" in the viewer's timezone.
export function formatDateTime(iso: string): string {
  return DATE_TIME.format(new Date(iso));
}

export function formatDay(iso: string): string {
  return DAY.format(new Date(iso));
}

// "in 3 days", "tomorrow", "2 hours ago".
export function formatRelative(iso: string, now: number = Date.now()): string {
  const diffMs = new Date(iso).getTime() - now;
  const rtf = new Intl.RelativeTimeFormat("en-IN", { numeric: "auto" });
  const minutes = Math.round(diffMs / 60_000);
  if (Math.abs(minutes) < 60) return rtf.format(minutes, "minute");
  const hours = Math.round(minutes / 60);
  if (Math.abs(hours) < 24) return rtf.format(hours, "hour");
  return rtf.format(Math.round(hours / 24), "day");
}

// The agent writes guests as ids (g1, g2) in warnings; show their names instead.
export function withGuestNames(text: string, names: Record<string, string>): string {
  return text.replace(/\bg\d+\b/g, (id) => names[id] ?? id);
}

// "Asha, Bina and 2 more"
export function listNames(names: string[], max = 3): string {
  if (names.length <= max) {
    return names.length > 1 ? `${names.slice(0, -1).join(", ")} and ${names.at(-1)}` : names.join("");
  }
  return `${names.slice(0, max).join(", ")} and ${names.length - max} more`;
}

// Value for <input type="datetime-local"> → ISO string with the viewer's timezone offset.
export function localInputToIso(value: string): string {
  return new Date(value).toISOString();
}

// A Date → "YYYY-MM-DDTHH:mm" in local time, for <input type="datetime-local">.
export function toLocalInput(date: Date): string {
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}
