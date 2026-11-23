import { useState } from "react";
import type { EnrichedItem, ItemStatus } from "../../api/types";
import { DraftChecksRow } from "../../components/DraftChecksRow";
import { getDraftChecks } from "../../lib/format";

export interface OriginalCardProps {
  item: EnrichedItem;
  onCopy: (text: string, toastMsg: string) => void;
  onUpdateStatus?: (itemId: number, status: ItemStatus, text?: string) => void;
  onOpenInChrome?: (tapLink: string, itemId: number) => void;
  isBusy?: boolean;
}

export function OriginalCard({
  item,
  onCopy,
  onUpdateStatus,
  onOpenInChrome,
  isBusy = false,
}: OriginalCardProps) {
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
  const idx = String(item.n).padStart(2, "0");
  const effectiveTapLink = current.tap_link || item.tap_link;

  return (
    <article
      className={`bg-surface border border-line hover:border-lineDefault rounded-[10px] overflow-hidden transition ${
        st === "sent" ? "opacity-70" : st === "skipped" ? "opacity-50" : ""
      }`}
    >
      {/* Compact Original Card Header */}
      <div className="px-3.5 py-2.5 border-b border-line bg-white/[0.015] flex items-center justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <span className="font-mono text-[11px] text-zinc-500 tabular-nums">#{idx}</span>
          <span className="px-1.5 py-0.5 rounded bg-accent/15 border border-accent/40 text-[9.5px] font-semibold uppercase tracking-wider text-orange-300">
            Original
          </span>
          <span className="text-xs font-medium text-zinc-300 truncate">
            {item.section || "@surdma"}
          </span>
        </div>
        <span
          className={`inline-flex items-center gap-1.5 text-[11px] font-medium shrink-0 ${
            st === "sent"
              ? "text-emerald-400"
              : st === "skipped"
                ? "text-zinc-500"
                : "text-zinc-400"
          }`}
        >
          <span className="font-mono text-zinc-500">{item.send_at || ""}</span>
          <span className={`w-1.5 h-1.5 rounded-full ${stDot}`} title={stLabel} />
        </span>
      </div>

      {/* Variant Tabs */}
      <div className="px-3 border-b border-line flex items-center justify-between gap-1 bg-white/[0.01]">
        <div
          className="flex items-center -mb-px"
          role="tablist"
          aria-label={`Original draft versions #${idx}`}
        >
          {variants.map((v, i) => (
            <button
              key={`${v.label}-${i}`}
              type="button"
              role="tab"
              aria-selected={i === activeVarIdx}
              onClick={() => setActiveVarIdx(i)}
              className={`px-2.5 py-1.5 text-[11.5px] font-medium border-b-2 transition cursor-pointer inline-flex items-center gap-1 ${
                i === activeVarIdx
                  ? "border-accent text-zinc-100 bg-white/[0.02]"
                  : "border-transparent text-zinc-500 hover:text-zinc-300"
              }`}
            >
              <span>V{i + 1}</span>
              <span className="text-[10px] opacity-75 font-normal">{v.angle}</span>
            </button>
          ))}
        </div>
        <button
          type="button"
          onClick={() =>
            onCopy(current.text, `Copied #${idx} V${activeVarIdx + 1} (${current.angle})`)
          }
          title="Copy selected draft"
          className="h-6 px-2 rounded bg-elevated hover:bg-hover border border-lineDefault text-[10.5px] font-medium text-zinc-300 hover:text-zinc-100 inline-flex items-center gap-1 cursor-pointer"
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

      {/* Read-Only Original Copy */}
      <div className="p-3.5 space-y-2.5">
        {item.context && (
          <p className="text-[11.5px] text-zinc-400 leading-snug border-l-2 border-lineStrong pl-2">
            {item.context}
          </p>
        )}

        <div className="rounded-md bg-input border border-line p-3 space-y-2">
          <p className="text-[13.5px] leading-[1.6] text-zinc-100 whitespace-pre-line break-words select-all">
            {current.text}
          </p>
          <div className="pt-2 border-t border-line/70 flex items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-1">
              <DraftChecksRow checks={checks} />
            </div>
            <span
              className={`font-mono text-[10.5px] tabular-nums shrink-0 ${
                checks.len > 280
                  ? "text-red-400 font-semibold"
                  : checks.len >= 260
                    ? "text-amber-400"
                    : "text-zinc-500"
              }`}
            >
              {checks.len}/280
            </span>
          </div>
        </div>

        {/* Actions */}
        <div className="flex items-center justify-between gap-1.5 pt-0.5">
          <div className="flex items-center gap-1.5">
            <a
              href={effectiveTapLink}
              target="_blank"
              rel="noopener noreferrer"
              className="h-7 px-3 rounded-md bg-accent hover:bg-accent-hover text-white text-[11.5px] font-semibold inline-flex items-center transition"
            >
              Post Original
            </a>
            {onOpenInChrome && (
              <button
                type="button"
                disabled={isBusy}
                onClick={() => onOpenInChrome(effectiveTapLink, item.id)}
                className="h-7 px-2.5 rounded-md bg-elevated hover:bg-hover border border-lineDefault text-zinc-200 text-[11.5px] font-medium transition cursor-pointer disabled:opacity-50"
              >
                Chrome
              </button>
            )}
          </div>
          {onUpdateStatus && (
            <div className="flex items-center gap-0.5">
              <button
                type="button"
                disabled={isBusy}
                onClick={() =>
                  onUpdateStatus(item.id, st === "sent" ? "unsent" : "sent", current.text)
                }
                className={`h-7 px-2 rounded text-[11px] font-medium ${
                  st === "sent" ? "text-emerald-400" : "text-zinc-400 hover:text-zinc-100"
                } hover:bg-elevated cursor-pointer disabled:opacity-50`}
              >
                {st === "sent" ? "Unsent" : "Sent"}
              </button>
              <button
                type="button"
                disabled={isBusy}
                onClick={() =>
                  onUpdateStatus(item.id, st === "skipped" ? "unsent" : "skipped", current.text)
                }
                className="h-7 px-2 rounded text-[11px] font-medium text-zinc-400 hover:text-zinc-100 hover:bg-elevated cursor-pointer disabled:opacity-50"
              >
                {st === "skipped" ? "Restore" : "Skip"}
              </button>
            </div>
          )}
        </div>
      </div>
    </article>
  );
}
