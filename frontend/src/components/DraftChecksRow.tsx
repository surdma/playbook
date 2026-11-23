import type { DraftChecks } from "../lib/format";

function CheckChip({
  ok,
  okText,
  warnText,
}: {
  ok: boolean;
  okText: string;
  warnText: string;
}) {
  return (
    <span
      className={`inline-flex items-center gap-1 text-[11px] ${
        ok ? "text-emerald-400/90" : "text-amber-400"
      }`}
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
        {ok ? (
          <polyline points="20 6 9 17 4 12" />
        ) : (
          <>
            <circle cx="12" cy="12" r="10" />
            <line x1="12" y1="8" x2="12" y2="12" />
            <line x1="12" y1="16" x2="12.01" y2="16" />
          </>
        )}
      </svg>
      {ok ? okText : warnText}
    </span>
  );
}

export function DraftChecksRow({ checks }: { checks: DraftChecks }) {
  return (
    <>
      <CheckChip ok={checks.under280} okText="Under 280" warnText={`${checks.len - 280} over`} />
      <span className="text-zinc-700">·</span>
      <CheckChip ok={checks.noHashtag} okText="No hashtags" warnText="Has hashtag" />
      <span className="text-zinc-700">·</span>
      <CheckChip ok={checks.noEmDash} okText="Clean voice" warnText="Em-dash" />
    </>
  );
}
