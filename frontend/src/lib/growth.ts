import type { EnrichedItem } from "../api/types";

export type SortMode = "growth" | "schedule" | "quality";

export const SORT_MODE_ORDER: SortMode[] = ["growth", "schedule", "quality"];

export const SORT_MODE_LABELS: Record<SortMode, string> = {
  growth: "Growth Priority",
  schedule: "Schedule",
  quality: "Top Quality",
};

export function nextSortMode(current: SortMode): SortMode {
  const idx = SORT_MODE_ORDER.indexOf(current);
  return SORT_MODE_ORDER[(idx + 1) % SORT_MODE_ORDER.length];
}

export function sortQueueItems(items: EnrichedItem[], mode: SortMode): EnrichedItem[] {
  const copy = [...items];
  if (mode === "schedule") {
    return copy.sort((a, b) => a.n - b.n);
  }
  if (mode === "quality") {
    return copy.sort(
      (a, b) =>
        (b.thread_intel?.quality_score ?? -1) - (a.thread_intel?.quality_score ?? -1) || a.n - b.n
    );
  }
  return copy.sort(
    (a, b) => (b.growth?.score ?? -1) - (a.growth?.score ?? -1) || a.n - b.n
  );
}
