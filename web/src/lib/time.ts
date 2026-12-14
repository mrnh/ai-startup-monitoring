/** "2026-12-07 17:04:06" (UTC, as stored by SQLite) -> "2026-12-07 18:04 CET" (Central Europe, DST-aware). */
export function formatRunTime(utc: string): string {
  const d = new Date(utc.replace(" ", "T") + "Z");
  if (Number.isNaN(d.getTime())) return utc.slice(0, 16);
  const parts = new Intl.DateTimeFormat("en-GB", {
    timeZone: "Europe/Berlin", year: "numeric", month: "2-digit", day: "2-digit",
    hour: "2-digit", minute: "2-digit", hourCycle: "h23", timeZoneName: "short",
  }).formatToParts(d);
  const p = (t: string) => parts.find((x) => x.type === t)?.value ?? "";
  const zone = p("timeZoneName").replace("GMT+1", "CET").replace("GMT+2", "CEST");
  return `${p("year")}-${p("month")}-${p("day")} ${p("hour")}:${p("minute")} ${zone}`;
}
