import { Check, Copy, FileText } from "lucide-react";
import { useState } from "react";
import { Badge } from "../../components/Badge";
import { Button } from "../../components/Button";
import { Card } from "../../components/Card";
import { Skeleton } from "../../components/Skeleton";

export interface ReportViewProps {
  reportMd: string | null | undefined;
  generated?: boolean;
  isLoading: boolean;
  onCopy: (text: string) => void;
}

export function ReportView({
  reportMd,
  generated = false,
  isLoading,
  onCopy,
}: ReportViewProps) {
  const [copied, setCopied] = useState(false);

  if (isLoading) {
    return (
      <Card className="space-y-3 p-6" aria-label="Loading batch report">
        <Skeleton className="h-6 w-64" />
        <Skeleton className="h-4 w-full" />
        <Skeleton className="h-4 w-5/6" />
        <Skeleton className="h-32 w-full" />
      </Card>
    );
  }

  if (!reportMd || !reportMd.trim()) {
    return (
      <Card className="flex flex-col items-center justify-center px-6 py-14 text-center">
        <div className="flex h-11 w-11 items-center justify-center rounded-card border border-obsidian-border-default bg-obsidian-elevated text-zinc-300">
          <FileText className="h-5 w-5" strokeWidth={1.6} />
        </div>
        <h2 className="mt-4 text-base font-semibold text-zinc-100">No report available</h2>
        <p className="mt-1.5 max-w-md text-sm text-zinc-400">
          Select an imported batch to view or export its Markdown report.
        </p>
      </Card>
    );
  }

  const handleCopy = () => {
    onCopy(reportMd);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1800);
  };

  return (
    <section aria-label="Batch Report" className="space-y-3.5">
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-card border border-obsidian-border-subtle bg-obsidian-surface px-4 py-2.5">
        <div className="flex items-center gap-2">
          <FileText className="h-4 w-4 text-zinc-400" strokeWidth={1.7} />
          <span className="text-xs font-medium text-zinc-200">Batch Markdown Report</span>
          <Badge tone={generated ? "moderate" : "prime"}>
            {generated ? "Synthesized from SQLite" : "Imported Report"}
          </Badge>
        </div>

        <Button variant="secondary" size="sm" onClick={handleCopy}>
          {copied ? (
            <>
              <Check className="h-3.5 w-3.5 text-signal-prime" strokeWidth={1.8} />
              <span>Copied Markdown</span>
            </>
          ) : (
            <>
              <Copy className="h-3.5 w-3.5" strokeWidth={1.7} />
              <span>Copy Markdown</span>
            </>
          )}
        </Button>
      </div>

      <Card className="p-5 sm:p-6">
        <div className="max-w-[72ch] space-y-2 font-mono text-xs leading-relaxed text-zinc-200 whitespace-pre-wrap break-words">
          {reportMd}
        </div>
      </Card>
    </section>
  );
}
