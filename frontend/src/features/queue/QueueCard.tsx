import { useState } from "react";
import type { EnrichedItem, ItemStatus } from "../../api/types";
import { DraftChecksRow } from "../../components/DraftChecksRow";
import { IntelPane } from "../../components/IntelPane";
import { getDraftChecks, getInitials, qualityPillClasses } from "../../lib/format";

export interface QueueCardProps {
  item: EnrichedItem;
  onCopy: (text: string, toastMsg: string) => void;
  onUpdateStatus?: (itemId: number, status: ItemStatus, text?: string) => void;
  onOpenInChrome?: (tapLink: string, itemId: number) => void;
  isBusy?: boolean;
}

export function QueueCard({
  item,
  onCopy,
  onUpdateStatus,
  onOpenInChrome,
  isBusy = false,
}: QueueCardProps) {
  const variants = item.draft_variants.length
    ? item.draft_variants
    : [
        {
          label: "Option 1",
          angle: "Primary",
          text: item.text || "",
          tap_link: item.tap_link || "",
        },
      ];

  const [activeVarIdx, setActiveVarIdx] = useState(0);
  const current = variants[Math.min(activeVarIdx, variants.length - 1)];
  const checks = getDraftChecks(current.text);

  const st = item.item_status || "unsent";
  const stLabel = st === "unsent" ? "Pending" : st === "sent" ? "Sent" : "Skipped";
  const stDot =
    st === "sent" ? "bg-emerald-400" : st === "skipped" ? "bg-red-400" : "bg-zinc-500";
  const type = item.kind || "reply";
  const idx = String(item.n).padStart(2, "0");

  const ai = item.author_intel;
  const handleRaw = String(ai.handle || item.author_handle || "surdma").replace(/^@/, "");
  const displayName = ai.display_name || handleRaw;
  const initials = getInitials(displayName, handleRaw);
  const ti = item.thread_intel;
  const primaryLabel = type === "quote" ? "Quote on X" : "Reply on X";
  const effectiveTapLink = current.tap_link || item.tap_link;

  return (
    <article
      className={`bg-surface border border-line hover:border-lineDefault rounded-[10px] overflow-hidden transition ${
        st === "sent" ? "opacity-75" : st === "skipped" ? "opacity-55" : ""
      }`}
    >
      {/* Card Header Strip */}
      <div className="px-4 py-2.5 border-b border-line bg-white/[0.015] flex flex-wrap items-center justify-between gap-2.5">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="w-8 h-8 rounded-md bg-elevated border border-lineDefault font-mono text-xs font-semibold grid place-items-center text-zinc-200 shrink-0">
            {initials}
          </div>
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-1.5">
              <span className="font-mono text-[11px] text-zinc-500 tabular-nums">#{idx}</span>
              <span
                className={`px-1.5 py-0.5 rounded text-[10px] font-semibold uppercase tracking-wider ${
                  type === "quote"
                    ? "bg-accent/15 border border-accent/40 text-orange-300"
                    : "bg-elevated border border-lineDefault text-zinc-300"
                }`}
              >
                {type}
              </span>
              <a
                href={`https://x.com/${handleRaw}`}
                target="_blank"
                rel="noopener noreferrer"
                className="text-sm font-semibold text-zinc-100 hover:underline tracking-tight"
              >
                {displayName}
              </a>
              {ai.cohort && (
                <span className="px-1.5 py-0.5 rounded bg-elevated border border-lineDefault text-[10.5px] font-medium text-zinc-300">
                  {ai.cohort}
                </span>
              )}
              {ai.prior_engaged && (
                <span className="px-1.5 py-0.5 rounded border border-dashed border-lineDefault text-[10px] text-zinc-500">
                  Prior
                </span>
              )}
            </div>
            <div className="flex flex-wrap items-center gap-2 mt-0.5 text-xs text-zinc-500">
              {item.section && <span className="text-zinc-400">{item.section}</span>}
              <span className="font-mono text-[11px] tabular-nums">
                Send {item.send_at || ""} WAT
              </span>
              {ai.followers ? (
                <span className="font-mono text-[11px] tabular-nums">
                  · {Number(ai.followers).toLocaleString()} followers
                </span>
              ) : null}
              {item.flag_over_45 && (
                <span className="px-1.5 py-0.5 rounded bg-amber-500/15 border border-amber-500/35 text-[10px] font-semibold text-amber-300">
                  &gt;45m OLD
                </span>
              )}
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2.5 shrink-0">
          {item.verified_on_x && (
            <a
              href={item.verified_url || "#"}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 h-6 px-2 rounded-md bg-emerald-500/12 border border-emerald-500/35 text-[11px] font-medium text-emerald-300 hover:bg-emerald-500/20 transition"
              title="Confirmed live on @surdma's X profile"
            >
              <svg
                className="w-3 h-3"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2.2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <polyline points="20 6 9 17 4 12" />
              </svg>
              <span>Verified on X</span>
            </a>
          )}
          {ti && (
            <span
              className={`inline-flex items-center gap-1.5 h-6 px-2 rounded-md border text-[11.5px] font-medium ${qualityPillClasses(
                item.growth?.tone || ti.grade_tone
              )}`}
              title={`Growth priority: ${item.growth?.why || "ranked by growth potential"}`}
            >
              <span className="font-mono font-semibold tabular-nums">
                {item.growth?.score ?? ti.quality_score}
              </span>
              <span>{item.growth?.grade || ti.grade}</span>
            </span>
          )}
          <span
            className={`inline-flex items-center gap-1.5 text-xs font-medium ${
              st === "sent"
                ? "text-emerald-400"
                : st === "skipped"
                  ? "text-zinc-500"
                  : "text-zinc-300"
            }`}
          >
            {stLabel}
            <span className={`w-1.5 h-1.5 rounded-full ${stDot}`} />
          </span>
        </div>
      </div>

      {/* Horizontal Split Body (stacks cleanly at xl, side-by-side at 2xl) */}
      <div className="grid grid-cols-1 2xl:grid-cols-[minmax(0,1fr)_minmax(0,1.08fr)]">
        <IntelPane item={item} />

        {/* Right Pane: 3 Read-Only Draft Versions */}
        <div className="flex flex-col justify-between bg-surface">
          {/* Draft Variant Tabs Header */}
          <div className="px-4 border-b border-line flex items-center justify-between gap-2 bg-white/[0.01]">
            <div
              className="flex items-center gap-0.5 -mb-px"
              role="tablist"
              aria-label={`Draft versions for item #${idx}`}
            >
              {variants.map((v, i) => (
                <button
                  key={`${v.label}-${i}`}
                  type="button"
                  role="tab"
                  aria-selected={i === activeVarIdx}
                  onClick={() => setActiveVarIdx(i)}
                  className={`flex-1 sm:flex-none px-3 py-2 text-xs font-medium border-b-2 transition cursor-pointer inline-flex items-center justify-center gap-1.5 ${
                    i === activeVarIdx
                      ? "border-accent text-zinc-100 bg-white/[0.02]"
                      : "border-transparent text-zinc-500 hover:text-zinc-300 hover:bg-white/[0.01]"
                  }`}
                >
                  <span>V{i + 1}</span>
                  <span className="text-[10.5px] opacity-75 font-normal">{v.angle}</span>
                </button>
              ))}
            </div>
            <button
              type="button"
              onClick={() =>
                onCopy(current.text, `Copied #${idx} V${activeVarIdx + 1} (${current.angle})`)
              }
              className="h-[26px] px-2 py-0.5 rounded bg-elevated hover:bg-hover border border-lineDefault text-[11px] font-medium text-zinc-300 hover:text-zinc-100 inline-flex items-center gap-1.5 transition cursor-pointer shrink-0"
            >
              <svg
                className="w-3 h-3"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.8"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <rect width="14" height="14" x="8" y="8" rx="2" ry="2" />
                <path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2" />
              </svg>
              <span>Copy</span>
            </button>
          </div>

          {/* Read-Only Draft Body + Strategic Angle */}
          <div className="p-3.5 sm:p-4 flex-1 flex flex-col justify-between gap-3">
            {item.context && (
              <div className="text-xs text-zinc-400 leading-relaxed border-l-2 border-lineStrong pl-2.5">
                <span className="text-zinc-300 font-medium">Angle:</span> {item.context}
              </div>
            )}

            {/* Clean Read-Only Editorial Draft Card */}
            <div className="rounded-lg bg-input border border-line p-3.5 flex-1 flex flex-col justify-between gap-2.5">
              <p className="text-[14.5px] leading-[1.6] text-zinc-100 whitespace-pre-line break-words select-all">
                {current.text}
              </p>
              <div className="pt-2 border-t border-line/70 flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-1.5">
                  <DraftChecksRow checks={checks} />
                </div>
                <span
                  className={`font-mono text-[11px] tabular-nums ${
                    checks.len > 280
                      ? "text-red-400 font-semibold"
                      : checks.len >= 260
                        ? "text-amber-400"
                        : "text-zinc-500"
                  }`}
                >
                  {checks.len} / 280 · {checks.words}w
                </span>
              </div>
            </div>

            {/* Disciplined Action Footer */}
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <a
                  href={effectiveTapLink}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="h-8 px-3.5 rounded-md bg-accent hover:bg-accent-hover active:bg-accent-pressed text-white text-xs font-semibold inline-flex items-center transition"
                >
                  {primaryLabel}
                </a>
                {onOpenInChrome && (
                  <button
                    type="button"
                    disabled={isBusy}
                    onClick={() => onOpenInChrome(effectiveTapLink, item.id)}
                    className="h-8 px-3 rounded-md bg-elevated hover:bg-hover border border-lineDefault hover:border-lineStrong text-zinc-100 text-xs font-medium transition cursor-pointer disabled:opacity-50"
                  >
                    Open in Chrome
                  </button>
                )}
              </div>

              {onUpdateStatus && (
                <div className="flex items-center gap-1">
                  <button
                    type="button"
                    disabled={isBusy}
                    onClick={() =>
                      onUpdateStatus(item.id, st === "sent" ? "unsent" : "sent", current.text)
                    }
                    className={`h-8 px-2.5 rounded-md text-xs font-medium ${
                      st === "sent" ? "text-emerald-400" : "text-zinc-400 hover:text-zinc-100"
                    } hover:bg-elevated transition cursor-pointer disabled:opacity-50`}
                  >
                    {st === "sent" ? "Mark Unsent" : "Mark Sent"}
                  </button>
                  <button
                    type="button"
                    disabled={isBusy}
                    onClick={() =>
                      onUpdateStatus(item.id, st === "skipped" ? "unsent" : "skipped", current.text)
                    }
                    className="h-8 px-2.5 rounded-md text-xs font-medium text-zinc-400 hover:text-zinc-100 hover:bg-elevated transition cursor-pointer disabled:opacity-50"
                  >
                    {st === "skipped" ? "Restore" : "Skip"}
                  </button>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </article>
  );
}
