import {
  AlertTriangle,
  BadgeCheck,
  Check,
  CheckCircle2,
  Clock,
  Copy,
  ExternalLink,
  Flame,
  MonitorPlay,
  RotateCcw,
  Save,
  ShieldAlert,
  ShieldCheck,
  SkipForward,
  Sparkles,
} from "lucide-react";
import { useState } from "react";
import type { EnrichedItem, GradeTone, ItemStatus } from "../../api/types";
import { Badge } from "../../components/Badge";
import { Button } from "../../components/Button";
import { Card } from "../../components/Card";
import { cn } from "../../lib/cn";
import { formatAge, formatCompact, formatKindLabel } from "../../lib/format";

function GradeIcon({ tone }: { tone: GradeTone }) {
  if (tone === "prime") return <Flame className="h-3.5 w-3.5" strokeWidth={1.7} />;
  if (tone === "strong") return <Sparkles className="h-3.5 w-3.5" strokeWidth={1.7} />;
  if (tone === "moderate") return <Clock className="h-3.5 w-3.5" strokeWidth={1.7} />;
  return <AlertTriangle className="h-3.5 w-3.5" strokeWidth={1.7} />;
}

export interface QueueCardProps {
  item: EnrichedItem;
  onCopy: (text: string) => void;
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
          text: item.text,
          tap_link: item.tap_link,
        },
      ];

  const [variantIdx, setVariantIdx] = useState(0);
  const [draftText, setDraftText] = useState<string>(variants[0].text);
  const [copied, setCopied] = useState(false);

  const activeVariant = variants[Math.min(variantIdx, variants.length - 1)];
  const isDirty = draftText.trim() !== activeVariant.text.trim();
  const charCount = draftText.length;
  const ti = item.thread_intel;
  const growth = item.growth;
  const isSafe = growth?.bot_safety === "Human spacing OK";

  const handleVariantChange = (idx: number) => {
    setVariantIdx(idx);
    setDraftText(variants[idx].text);
  };

  const handleCopy = () => {
    onCopy(draftText);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1800);
  };

  const statusTone =
    item.item_status === "sent"
      ? "prime"
      : item.item_status === "skipped"
        ? "stale"
        : "neutral";

  const primaryCtaLabel =
    item.kind === "quote" || item.kind === "spare_quote"
      ? "Quote on X"
      : item.kind === "original"
        ? "Post Original"
        : "Reply on X";

  const effectiveTapLink = activeVariant.tap_link || item.tap_link;

  return (
    <Card className="overflow-hidden transition-colors duration-150 hover:border-obsidian-border-default">
      {/* Top signal header bar */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-obsidian-border-subtle bg-obsidian-inset px-4 py-2.5">
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-mono text-xs font-semibold text-zinc-400 tabular-nums">
            #{item.n}
          </span>
          <Badge tone="neutral">{formatKindLabel(item.kind)}</Badge>
          {item.section && (
            <span className="text-xs text-zinc-400">{item.section}</span>
          )}
          {item.send_at && (
            <span className="inline-flex items-center gap-1 font-mono text-xs text-zinc-400 tabular-nums">
              <Clock className="h-3.5 w-3.5 text-zinc-500" strokeWidth={1.6} />
              {item.send_at} WAT
            </span>
          )}
          <Badge tone={statusTone} className="capitalize">
            {item.item_status}
          </Badge>
          {item.verified_on_x && (
            <Badge tone="prime">
              <BadgeCheck className="h-3.5 w-3.5" strokeWidth={1.7} />
              <span>Verified on X</span>
            </Badge>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {growth ? (
            <Badge
              tone={growth.tone}
              title={growth.why}
              className="font-mono tabular-nums"
            >
              <GradeIcon tone={growth.tone} />
              <span>{growth.score}</span>
              <span className="font-sans font-medium">{growth.grade}</span>
            </Badge>
          ) : (
            <Badge tone="neutral">Original Post</Badge>
          )}
          {ti && (
            <span className="font-mono text-xs text-zinc-400 tabular-nums">
              Q:{ti.quality_score}
            </span>
          )}
        </div>
      </div>

      {/* Split-Body Editorial Decision Dossier */}
      <div className="grid grid-cols-1 divide-y divide-obsidian-border-subtle lg:grid-cols-12 lg:divide-x lg:divide-y-0">
        {/* Left Pane: Author + Source Tweet + Telemetry */}
        <div className="space-y-3 p-4 lg:col-span-6">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <div className="flex items-center gap-2">
                <span className="text-sm font-semibold text-zinc-100">
                  {item.author_intel.display_name}
                </span>
                <span className="font-mono text-xs text-zinc-400">
                  @{item.author_intel.handle}
                </span>
              </div>
              <div className="mt-0.5 flex flex-wrap items-center gap-2 text-xs text-zinc-400">
                <span>{item.author_intel.cohort}</span>
                {item.author_intel.followers !== null && (
                  <span className="font-mono tabular-nums">
                    {formatCompact(item.author_intel.followers)} followers
                  </span>
                )}
                {item.author_intel.prior_engaged && (
                  <Badge tone="prime">Prior engaged</Badge>
                )}
              </div>
            </div>

            {item.thread_url && (
              <a
                href={item.thread_url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex min-h-[36px] items-center gap-1 rounded-control border border-obsidian-border-default bg-obsidian-elevated px-2.5 py-1 text-xs font-medium text-zinc-200 transition-colors duration-150 hover:border-obsidian-border-strong hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-vermilion"
              >
                <span>Open Thread</span>
                <ExternalLink className="h-3.5 w-3.5" strokeWidth={1.6} />
              </a>
            )}
          </div>

          {item.source_tweet?.text ? (
            <blockquote className="rounded-control border border-obsidian-border-subtle bg-obsidian-input p-3 text-sm leading-relaxed text-zinc-200 whitespace-pre-wrap">
              {item.source_tweet.text}
            </blockquote>
          ) : item.context ? (
            <p className="rounded-control border border-obsidian-border-subtle bg-obsidian-input p-3 text-sm leading-relaxed text-zinc-300">
              {item.context}
            </p>
          ) : null}

          {ti && (
            <div className="grid grid-cols-3 gap-2 sm:grid-cols-6">
              {[
                { label: "Views", value: ti.views },
                { label: "Likes", value: ti.likes },
                { label: "Replies", value: ti.replies },
                { label: "Age", value: formatAge(ti.age_min) },
                { label: "Views/m", value: ti.views_per_min },
                { label: "Thread", value: ti.saturation_label },
              ].map((stat) => (
                <div
                  key={stat.label}
                  className="rounded-control border border-obsidian-border-subtle bg-obsidian-inset px-2.5 py-1.5"
                >
                  <div className="text-[11px] text-zinc-400">{stat.label}</div>
                  <div className="mt-0.5 font-mono text-xs font-medium text-zinc-100 tabular-nums">
                    {stat.value}
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* Anti-bot safety & risk flags */}
          {growth && (
            <div className="flex flex-wrap items-center gap-1.5 pt-0.5">
              <Badge tone={isSafe ? "prime" : "moderate"}>
                {isSafe ? (
                  <ShieldCheck className="h-3.5 w-3.5" strokeWidth={1.7} />
                ) : (
                  <ShieldAlert className="h-3.5 w-3.5" strokeWidth={1.7} />
                )}
                <span>{growth.bot_safety}</span>
              </Badge>
              {growth.risk_flags.map((flag) => (
                <Badge key={flag} tone="stale">
                  {flag}
                </Badge>
              ))}
            </div>
          )}
        </div>

        {/* Right Pane: Draft Variants + Editable Draft + Actions */}
        <div className="flex flex-col justify-between gap-3 p-4 lg:col-span-6">
          <div className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div
                role="tablist"
                aria-label={`Draft variants for item ${item.n}`}
                className="inline-flex rounded-control border border-obsidian-border-subtle bg-obsidian-inset p-0.5"
              >
                {variants.map((v, idx) => {
                  const selected = idx === variantIdx;
                  return (
                    <button
                      key={`${v.label}-${idx}`}
                      role="tab"
                      type="button"
                      aria-selected={selected}
                      onClick={() => handleVariantChange(idx)}
                      className={cn(
                        "min-h-[32px] rounded-tag px-2.5 py-1 text-xs font-medium transition-colors duration-150 cursor-pointer",
                        "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-vermilion",
                        selected
                          ? "bg-obsidian-elevated text-zinc-100"
                          : "text-zinc-400 hover:text-zinc-200"
                      )}
                    >
                      {v.angle || v.label}
                    </button>
                  );
                })}
              </div>

              <div className="flex items-center gap-2">
                {isDirty && onUpdateStatus && (
                  <>
                    <Button
                      variant="ghost"
                      size="sm"
                      disabled={isBusy}
                      onClick={() => setDraftText(activeVariant.text)}
                      aria-label="Reset draft changes"
                    >
                      <RotateCcw className="h-3.5 w-3.5" strokeWidth={1.7} />
                      <span>Reset</span>
                    </Button>
                    <Button
                      variant="secondary"
                      size="sm"
                      disabled={isBusy}
                      onClick={() => onUpdateStatus(item.id, item.item_status, draftText)}
                    >
                      <Save className="h-3.5 w-3.5" strokeWidth={1.7} />
                      <span>Save Edit</span>
                    </Button>
                  </>
                )}
                <span
                  className={cn(
                    "font-mono text-xs tabular-nums",
                    charCount > 280 ? "text-signal-danger" : "text-zinc-400"
                  )}
                >
                  {charCount}/280
                </span>
              </div>
            </div>

            <label className="sr-only" htmlFor={`draft-${item.id}`}>
              Draft text for item #{item.n}
            </label>
            <textarea
              id={`draft-${item.id}`}
              rows={3}
              value={draftText}
              onChange={(e) => setDraftText(e.target.value)}
              className="w-full resize-y rounded-control border border-obsidian-border-default bg-obsidian-input p-3 text-sm leading-relaxed text-zinc-100 placeholder:text-zinc-500 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-vermilion"
            />

            {item.context && item.source_tweet?.text && (
              <p className="text-xs leading-relaxed text-zinc-400">
                <span className="font-medium text-zinc-300">Angle:</span> {item.context}
              </p>
            )}
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 border-t border-obsidian-border-subtle pt-3">
            <div className="flex flex-wrap items-center gap-1.5">
              <Button variant="secondary" size="sm" onClick={handleCopy}>
                {copied ? (
                  <>
                    <Check className="h-3.5 w-3.5 text-signal-prime" strokeWidth={1.8} />
                    <span>Copied</span>
                  </>
                ) : (
                  <>
                    <Copy className="h-3.5 w-3.5" strokeWidth={1.7} />
                    <span>Copy Draft</span>
                  </>
                )}
              </Button>

              {onUpdateStatus && (
                <>
                  <Button
                    variant={item.item_status === "sent" ? "ghost" : "secondary"}
                    size="sm"
                    disabled={isBusy}
                    onClick={() =>
                      onUpdateStatus(
                        item.id,
                        item.item_status === "sent" ? "unsent" : "sent",
                        isDirty ? draftText : undefined
                      )
                    }
                  >
                    <CheckCircle2
                      className={cn(
                        "h-3.5 w-3.5",
                        item.item_status === "sent" ? "text-signal-prime" : ""
                      )}
                      strokeWidth={1.7}
                    />
                    <span>{item.item_status === "sent" ? "Mark Unsent" : "Mark Sent"}</span>
                  </Button>

                  <Button
                    variant={item.item_status === "skipped" ? "ghost" : "danger"}
                    size="sm"
                    disabled={isBusy}
                    onClick={() =>
                      onUpdateStatus(
                        item.id,
                        item.item_status === "skipped" ? "unsent" : "skipped"
                      )
                    }
                  >
                    <SkipForward className="h-3.5 w-3.5" strokeWidth={1.7} />
                    <span>{item.item_status === "skipped" ? "Unskip" : "Skip"}</span>
                  </Button>
                </>
              )}
            </div>

            <div className="flex flex-wrap items-center gap-1.5">
              {onOpenInChrome && (
                <Button
                  variant="secondary"
                  size="sm"
                  disabled={isBusy}
                  onClick={() => onOpenInChrome(effectiveTapLink, item.id)}
                >
                  <MonitorPlay className="h-3.5 w-3.5" strokeWidth={1.7} />
                  <span>Open in Chrome</span>
                </Button>
              )}

              <a
                href={effectiveTapLink}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex min-h-[36px] items-center justify-center gap-1.5 rounded-control border border-vermilion bg-vermilion px-3.5 py-1.5 text-xs font-medium text-white transition-colors duration-150 hover:bg-vermilion-hover active:bg-vermilion-pressed focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-vermilion focus-visible:ring-offset-2 focus-visible:ring-offset-obsidian-canvas"
              >
                <span>{primaryCtaLabel}</span>
                <ExternalLink className="h-3.5 w-3.5" strokeWidth={1.7} />
              </a>
            </div>
          </div>
        </div>
      </div>
    </Card>
  );
}
