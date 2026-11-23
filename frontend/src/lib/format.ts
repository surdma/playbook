export function formatCompact(n: number | null | undefined): string {
  if (n === null || n === undefined) return "—";
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(1).replace(/\.0$/, "")}M`;
  if (n >= 1_000) return `${(n / 1_000).toFixed(1).replace(/\.0$/, "")}K`;
  return String(n);
}

export function formatAge(ageMin: number | null | undefined): string {
  if (ageMin === null || ageMin === undefined) return "—";
  if (ageMin < 60) return `${ageMin}m`;
  const h = Math.floor(ageMin / 60);
  const m = ageMin % 60;
  return m > 0 ? `${h}h ${m}m` : `${h}h`;
}

export function formatKindLabel(kind: string): string {
  switch (kind) {
    case "reply":
    case "spare_reply":
      return "Reply";
    case "quote":
    case "spare_quote":
      return "Quote";
    case "original":
      return "Original";
    case "repost":
      return "Repost";
    default:
      return kind;
  }
}
