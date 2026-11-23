import { useMemo } from "react";
import { renderMarkdownHtml } from "../../lib/format";

export interface ReportViewProps {
  reportMd: string | null | undefined;
  reportFilename?: string;
  isLoading: boolean;
  onCopy: (text: string, toastMsg: string) => void;
}

export function ReportView({
  reportMd,
  reportFilename = "report.md",
  isLoading,
  onCopy,
}: ReportViewProps) {
  const html = useMemo(() => (reportMd ? renderMarkdownHtml(reportMd) : ""), [reportMd]);

  if (isLoading) {
    return (
      <div
        className="bg-surface border border-line rounded-[10px] p-6 sm:p-7 space-y-3 animate-pulse"
        aria-label="Loading batch report"
      >
        <div className="h-5 w-48 bg-elevated rounded" />
        <div className="h-4 w-full bg-elevated rounded" />
        <div className="h-32 w-full bg-elevated rounded" />
      </div>
    );
  }

  if (!reportMd || !reportMd.trim()) {
    return (
      <div className="bg-surface border border-dashed border-lineDefault rounded-[10px] p-10 text-center text-xs text-zinc-500">
        No matching Markdown report for this batch.
      </div>
    );
  }

  return (
    <div className="bg-surface border border-line rounded-[10px] p-6 sm:p-7">
      <div className="flex items-center justify-between pb-4 mb-5 border-b border-line">
        <span className="font-mono text-xs text-zinc-400">{reportFilename}</span>
        <button
          type="button"
          onClick={() => onCopy(reportMd, "Copied Markdown report")}
          className="h-8 px-3 rounded-md bg-elevated hover:bg-hover border border-lineDefault text-xs text-zinc-200 cursor-pointer"
        >
          Copy Markdown
        </button>
      </div>
      <div
        className="prose-md max-w-[74ch]"
        dangerouslySetInnerHTML={{ __html: html }}
      />
    </div>
  );
}
