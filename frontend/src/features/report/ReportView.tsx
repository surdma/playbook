import { useMemo } from "react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import { Skeleton } from "@/components/ui/skeleton";
import { renderMarkdownHtml } from "@/lib/format";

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
      <Card
        className="bg-surface border-line rounded-[10px] p-6 sm:p-7 flex flex-col gap-3 shadow-none"
        aria-label="Loading batch report"
      >
        <Skeleton className="h-5 w-48 bg-elevated rounded" />
        <Skeleton className="h-4 w-full bg-elevated rounded" />
        <Skeleton className="h-32 w-full bg-elevated rounded" />
      </Card>
    );
  }

  if (!reportMd || !reportMd.trim()) {
    return (
      <Card className="bg-surface border-dashed border-lineDefault rounded-[10px] p-10 text-center text-xs text-zinc-500 shadow-none">
        No matching Markdown report for this batch.
      </Card>
    );
  }

  return (
    <Card className="bg-surface border-line rounded-[10px] p-6 sm:p-7 shadow-none">
      <div className="flex items-center justify-between pb-4">
        <span className="font-mono text-xs text-zinc-400">{reportFilename}</span>
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={() => onCopy(reportMd, "Copied Markdown report")}
          className="h-8 px-3 rounded-md bg-elevated hover:bg-hover border-lineDefault text-xs text-zinc-200 hover:text-zinc-100 shadow-none"
        >
          Copy Markdown
        </Button>
      </div>
      <Separator className="bg-line mb-5" />
      <div
        className="prose-md max-w-[74ch]"
        dangerouslySetInnerHTML={{ __html: html }}
      />
    </Card>
  );
}
