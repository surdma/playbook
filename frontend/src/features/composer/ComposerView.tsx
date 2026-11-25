import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { useChat } from "@ai-sdk/react";
import { DefaultChatTransport, getToolName, isToolUIPart } from "ai";
import {
  AlertCircle,
  ArrowUpRight,
  Check,
  Chrome,
  Copy,
  CornerUpLeft,
  ExternalLink,
  Heart,
  Loader2,
  PenLine,
  Quote,
  RefreshCw,
  Repeat2,
  RotateCcw,
  Search,
  Sparkles,
  Trash2,
  Wand2,
} from "lucide-react";
import { API_BASE, apiClient } from "@/api/client";
import type {
  ComposerDraftVariant,
  ComposerInspectResponse,
  ComposerIntentType,
  ComposerStatusResponse,
  ComposerToolDraftsOutput,
  IntentBuildPayload,
} from "@/api/types";
import { DraftChecksRow } from "@/components/DraftChecksRow";
import {
  Conversation,
  ConversationContent,
  ConversationEmptyState,
  ConversationScrollButton,
} from "@/components/ai-elements/conversation";
import {
  Message,
  MessageAction,
  MessageActions,
  MessageContent,
  MessageResponse,
} from "@/components/ai-elements/message";
import {
  PromptInput,
  PromptInputSubmit,
  PromptInputTextarea,
  PromptInputToolbar,
  PromptInputTools,
} from "@/components/ai-elements/prompt-input";
import { Reasoning } from "@/components/ai-elements/reasoning";
import { Suggestion, Suggestions } from "@/components/ai-elements/suggestion";
import { Tool, ToolContent, ToolHeader } from "@/components/ai-elements/tool";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Separator } from "@/components/ui/separator";
import { Textarea } from "@/components/ui/textarea";
import { getDraftChecks } from "@/lib/format";
import { cn } from "@/lib/utils";

const COMP_TYPES: {
  id: ComposerIntentType;
  label: string;
  icon: typeof CornerUpLeft;
}[] = [
  { id: "reply", label: "Reply", icon: CornerUpLeft },
  { id: "quote", label: "Quote", icon: Quote },
  { id: "original", label: "Original", icon: PenLine },
  { id: "like", label: "Like", icon: Heart },
  { id: "repost", label: "Repost", icon: Repeat2 },
];

const QUICK_REFINEMENTS: { label: string; prompt: string }[] = [
  {
    label: "Tighten",
    prompt: "Tighten my current draft so it hits harder with asymmetric pacing, keeping @surdma voice.",
  },
  {
    label: "Gist / Naija",
    prompt: "Rewrite my current draft with natural Lagos cadence (Gist & Banter or Sharp Vernacular / Pidgin Touch if it fits).",
  },
  {
    label: "Humanize",
    prompt: "Humanize and audit my current draft. Strip every AI tell, contrast cliché, em-dash, or empty wrap-up.",
  },
  {
    label: "3 Dynamic Tones",
    prompt:
      "Pick the 3 best tones out of Gist & Banter, Dry / Deadpan Wit, Playful Provocation, Raw Field Notes, and Sharp Vernacular / Pidgin Touch for this thread's mood and context.",
  },
];

const STARTER_SUGGESTIONS = [
  "Pick 3 dynamic tones for this thread's mood & context",
  "Rewrite my draft — asymmetric pacing, zero AI tells",
  "Write 3 original takes across Raw Field Notes, Dry Wit & Gist",
  "Should I reply to OP or a top commenter? Audit my angle",
];

const BANNED_TELLS = [
  "here's the thing",
  "let's talk about",
  "hot take:",
  "unpopular opinion:",
  "game-changer",
  "delve",
  "leverage",
  "unlock",
  "seamless",
  "robust",
  "let that sink in",
  "what are your thoughts?",
  "thoughts?",
  "agree?",
];

const TWEET_URL_REGEX = /(?:https?:\/\/)?(?:www\.)?(?:x\.com|twitter\.com)\/([A-Za-z0-9_]+)\/status\/(\d+)/;

function extractTweetId(raw: string): string {
  const m = raw.trim().match(TWEET_URL_REGEX);
  return m ? m[2] : raw.trim();
}

function detectAiTells(text: string): string[] {
  const lower = text.toLowerCase();
  const hits = BANNED_TELLS.filter((phrase) => lower.includes(phrase));
  if (/\bit(?:'s| is) not [^,.!?]+,\s*it(?:'s| is)\b/i.test(text)) {
    hits.push("it's not X, it's Y");
  }
  return hits;
}

export interface ComposerViewProps {
  onBuildIntent: (payload: IntentBuildPayload, useAttachedChrome: boolean) => void;
  onCopy?: (text: string, msg: string) => void;
  isBuilding?: boolean;
}

export function ComposerView({
  onBuildIntent,
  onCopy,
  isBuilding = false,
}: ComposerViewProps) {
  const [compType, setCompType] = useState<ComposerIntentType>("reply");
  const [tweetId, setTweetId] = useState("");
  const [threadUrl, setThreadUrl] = useState("");
  const [text, setText] = useState("");
  const [promptInput, setPromptInput] = useState("");

  const [engineStatus, setEngineStatus] = useState<ComposerStatusResponse | null>(null);
  const [inspectedTarget, setInspectedTarget] = useState<ComposerInspectResponse | null>(null);
  const [isInspecting, setIsInspecting] = useState(false);
  const [inspectError, setInspectError] = useState<string | null>(null);
  const [loadedVariantKey, setLoadedVariantKey] = useState<string | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const transport = useMemo(
    () => new DefaultChatTransport({ api: `${API_BASE}/composer/chat` }),
    []
  );

  const {
    messages,
    sendMessage,
    status,
    stop,
    regenerate,
    setMessages,
    error,
    clearError,
  } = useChat({ transport });

  useEffect(() => {
    let active = true;
    apiClient
      .getComposerStatus()
      .then((res) => {
        if (active) setEngineStatus(res);
      })
      .catch(() => {
        // Ignore offline/test env errors; badge defaults gracefully
      });
    return () => {
      active = false;
    };
  }, []);

  const showTweetId = compType === "reply" || compType === "like" || compType === "repost";
  const showThreadUrl = compType === "quote";
  const showText = compType === "reply" || compType === "quote" || compType === "original";

  const checks = useMemo(() => getDraftChecks(text), [text]);
  const aiTells = useMemo(() => detectAiTells(text), [text]);

  const composerContext = useMemo(
    () => ({
      actionType: compType,
      tweetId: showTweetId ? extractTweetId(tweetId) || null : inspectedTarget?.tweet_id ?? null,
      threadUrl: showThreadUrl ? threadUrl.trim() || null : inspectedTarget?.thread_url ?? null,
      currentDraft: text,
      targetTweetText: inspectedTarget?.text ?? null,
      targetHandle: inspectedTarget?.handle ?? null,
    }),
    [compType, showTweetId, tweetId, showThreadUrl, threadUrl, text, inspectedTarget]
  );

  const dispatchPrompt = useCallback(
    (promptText: string) => {
      const cleaned = promptText.trim();
      if (!cleaned) return;
      clearError();
      sendMessage(
        { text: cleaned },
        {
          body: { context: composerContext },
        }
      );
      setPromptInput("");
    },
    [clearError, sendMessage, composerContext]
  );

  const handlePromptSubmit = (e: FormEvent) => {
    e.preventDefault();
    dispatchPrompt(promptInput);
  };

  const handleTweetIdChange = (raw: string) => {
    const match = raw.match(TWEET_URL_REGEX);
    if (match) {
      setTweetId(match[2]);
      setThreadUrl(`https://x.com/${match[1]}/status/${match[2]}`);
    } else {
      setTweetId(raw);
    }
  };

  const handleThreadUrlChange = (raw: string) => {
    setThreadUrl(raw);
    const match = raw.match(TWEET_URL_REGEX);
    if (match) {
      setTweetId(match[2]);
    }
  };

  const handleInspectTarget = async () => {
    const tid = showTweetId ? extractTweetId(tweetId) : "";
    const url = showThreadUrl ? threadUrl.trim() : threadUrl.trim();
    if (!tid && !url) {
      setInspectError("Paste a Tweet ID or X status URL first.");
      return;
    }
    setIsInspecting(true);
    setInspectError(null);
    try {
      const res = await apiClient.inspectComposerTarget({
        tweet_id: tid || null,
        thread_url: url || null,
      });
      setInspectedTarget(res);
      if (res.tweet_id && !tweetId) setTweetId(res.tweet_id);
      if (res.thread_url && !threadUrl) setThreadUrl(res.thread_url);
      if (!res.found && res.note) {
        setInspectError(res.note);
      }
    } catch (err) {
      setInspectError(err instanceof Error ? err.message : "Could not inspect target tweet.");
    } finally {
      setIsInspecting(false);
    }
  };

  const handleCopyText = (value: string, key: string, toastMsg: string) => {
    if (onCopy) {
      onCopy(value, toastMsg);
    } else if (navigator.clipboard?.writeText) {
      navigator.clipboard.writeText(value).catch(() => {});
    }
    setCopiedId(key);
    window.setTimeout(() => {
      setCopiedId((cur) => (cur === key ? null : cur));
    }, 1500);
  };

  const handleLoadVariant = (variant: ComposerDraftVariant, key: string) => {
    setText(variant.text);
    setLoadedVariantKey(key);
    window.setTimeout(() => {
      setLoadedVariantKey((cur) => (cur === key ? null : cur));
    }, 1800);
  };

  const trigger = (useAttachedChrome: boolean) => {
    onBuildIntent(
      {
        type: compType,
        text: showText ? text : "",
        tweet_id: showTweetId ? tweetId.trim() || null : null,
        thread_url: showThreadUrl ? threadUrl.trim() || null : null,
      },
      useAttachedChrome
    );
  };

  const clearActionDesk = () => {
    setTweetId("");
    setThreadUrl("");
    setText("");
    setInspectedTarget(null);
    setInspectError(null);
  };

  const isBusy = status === "streaming" || status === "submitted";

  return (
    <div className="grid grid-cols-1 xl:grid-cols-[minmax(0,1.25fr)_420px] gap-4 items-start">
      {/* LEFT PANE: AI Drafting Co-Pilot (ai-elements + @ai-sdk/react useChat) */}
      <Card className="bg-surface border-line rounded-[10px] shadow-none flex flex-col h-[calc(100dvh-132px)] min-h-[560px] max-h-[820px] overflow-hidden">
        {/* Studio Header */}
        <div className="flex items-center justify-between gap-3 px-4 py-3 border-b border-line bg-surface shrink-0">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="size-7 rounded-[6px] bg-elevated border border-lineDefault grid place-items-center text-accent shrink-0">
              <Sparkles className="size-3.5" />
            </div>
            <div className="min-w-0">
              <h2 className="text-sm font-semibold text-zinc-100 leading-tight truncate">
                Voice Co-Pilot
              </h2>
              <p className="text-[11.5px] text-zinc-500 truncate">
                @surdma drafting studio · AI SDK stream
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <Badge
              variant="outline"
              className="h-6 px-2 rounded-[4px] bg-input border-line font-mono text-[10.5px] font-normal text-zinc-400 gap-1.5"
            >
              <span
                className={cn(
                  "size-1.5 rounded-full",
                  engineStatus?.live ? "bg-emerald-400" : "bg-zinc-500"
                )}
              />
              <span>
                {engineStatus
                  ? `${engineStatus.provider} · ${engineStatus.model}`
                  : "auravibe-voice-v1"}
              </span>
            </Badge>

            {messages.length > 0 && (
              <Button
                type="button"
                variant="ghost"
                size="sm"
                onClick={() => {
                  stop();
                  setMessages([]);
                  clearError();
                }}
                className="h-7 px-2 rounded-[6px] text-xs text-zinc-400 hover:text-zinc-100 hover:bg-elevated gap-1"
              >
                <Trash2 className="size-3.5" />
                <span>Reset</span>
              </Button>
            )}
          </div>
        </div>

        {/* Inline Error Banner */}
        {error && (
          <div className="px-4 pt-3 shrink-0">
            <Alert
              variant="destructive"
              className="flex items-center justify-between gap-3 px-3.5 py-2 rounded-[6px] bg-red-500/10 border-red-500/35 text-xs text-red-300"
            >
              <div className="flex items-center gap-2 min-w-0">
                <AlertCircle className="size-3.5 shrink-0" />
                <AlertDescription className="text-xs text-red-300 truncate">
                  {error.message || "Composer stream interrupted."}
                </AlertDescription>
              </div>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => regenerate({ body: { context: composerContext } })}
                className="h-6 px-2.5 rounded-[6px] bg-elevated border-lineStrong text-zinc-100 hover:bg-hover text-[11px] shadow-none shrink-0"
              >
                Retry
              </Button>
            </Alert>
          </div>
        )}

        {/* Conversation Stream */}
        <Conversation>
          <ConversationContent>
            {messages.length === 0 ? (
              <ConversationEmptyState
                icon={<Wand2 className="size-4 text-zinc-300" />}
                title="Draft in @surdma's voice"
                description="Paste a Tweet ID or URL on the right, or describe your angle below. Every proposed draft is voice-audited and ready to load in one click."
              >
                <Suggestions className="justify-center mt-2 max-w-lg">
                  {STARTER_SUGGESTIONS.map((s) => (
                    <Suggestion key={s} suggestion={s} onClick={dispatchPrompt} />
                  ))}
                </Suggestions>
              </ConversationEmptyState>
            ) : (
              messages.map((message, mIdx) => {
                const isLastAssistant =
                  message.role === "assistant" && mIdx === messages.length - 1;
                const plainText = message.parts
                  .filter((p) => p.type === "text")
                  .map((p) => p.text)
                  .join("\n")
                  .trim();

                return (
                  <Message key={message.id} from={message.role}>
                    <MessageContent>
                      {message.parts.map((part, pIdx) => {
                        if (part.type === "reasoning") {
                          return (
                            <Reasoning
                              key={`${message.id}-r-${pIdx}`}
                              isStreaming={part.state === "streaming"}
                            >
                              {part.text}
                            </Reasoning>
                          );
                        }

                        if (part.type === "text") {
                          return (
                            <MessageResponse key={`${message.id}-t-${pIdx}`}>
                              {part.text}
                            </MessageResponse>
                          );
                        }

                        if (isToolUIPart(part)) {
                          const toolName = getToolName(part);

                          if (toolName === "inspectTargetTweet") {
                            const output =
                              part.state === "output-available"
                                ? (part.output as ComposerInspectResponse)
                                : null;
                            return (
                              <Tool key={part.toolCallId}>
                                <ToolHeader
                                  title="Target Tweet Context"
                                  state={part.state}
                                  meta={output?.handle ? `@${output.handle}` : output?.tweet_id}
                                />
                                {output && (
                                  <ToolContent>
                                    {output.found && output.text ? (
                                      <p className="text-xs text-zinc-300 leading-relaxed border-l-2 border-lineStrong pl-2.5">
                                        {output.text}
                                      </p>
                                    ) : (
                                      <p className="text-xs text-zinc-500">
                                        {output.note || "No cached tweet text found."}
                                      </p>
                                    )}
                                  </ToolContent>
                                )}
                              </Tool>
                            );
                          }

                          if (toolName === "proposeDrafts") {
                            const output =
                              part.state === "output-available"
                                ? (part.output as ComposerToolDraftsOutput)
                                : null;
                            return (
                              <Tool key={part.toolCallId}>
                                <ToolHeader
                                  title="Voice-Audited Drafts"
                                  state={part.state}
                                  meta={
                                    output
                                      ? `${output.variants.length} options · ${output.actionType}`
                                      : undefined
                                  }
                                />
                                {output && output.variants.length > 0 && (
                                  <ToolContent>
                                    <div className="space-y-2">
                                      {output.variants.map((variant, vIdx) => {
                                        const vKey = `${part.toolCallId}-${vIdx}`;
                                        const isLoaded = loadedVariantKey === vKey;
                                        const isCopied = copiedId === vKey;
                                        return (
                                          <div
                                            key={vKey}
                                            className="rounded-[6px] bg-surface border border-line hover:border-lineDefault p-3 space-y-2 transition-colors"
                                          >
                                            <div className="flex items-center justify-between gap-2">
                                              <div className="flex items-center gap-1.5 min-w-0">
                                                <Badge
                                                  variant="outline"
                                                  className="h-5 px-1.5 rounded-[4px] bg-elevated border-lineDefault text-[10.5px] font-medium text-zinc-200"
                                                >
                                                  {variant.label}
                                                </Badge>
                                                <span className="text-[11px] text-zinc-400 truncate">
                                                  {variant.angle}
                                                </span>
                                              </div>
                                              <div className="flex items-center gap-2 shrink-0">
                                                <span
                                                  className={cn(
                                                    "font-mono text-[10.5px] tabular-nums",
                                                    variant.audit.under280
                                                      ? "text-zinc-500"
                                                      : "text-red-400 font-semibold"
                                                  )}
                                                >
                                                  {variant.audit.length}/280
                                                </span>
                                                <Badge
                                                  variant="outline"
                                                  className={cn(
                                                    "h-5 px-1.5 rounded-[4px] font-mono text-[10px]",
                                                    variant.audit.passed
                                                      ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-300"
                                                      : "bg-amber-500/10 border-amber-500/30 text-amber-300"
                                                  )}
                                                >
                                                  {variant.audit.passed ? "Clean" : "Check"}
                                                </Badge>
                                              </div>
                                            </div>

                                            <p className="text-[13.5px] text-zinc-100 leading-relaxed whitespace-pre-wrap">
                                              {variant.text}
                                            </p>

                                            <div className="flex items-center justify-between gap-2 pt-1">
                                              <div className="flex items-center gap-1.5">
                                                <Button
                                                  type="button"
                                                  size="sm"
                                                  onClick={() => handleLoadVariant(variant, vKey)}
                                                  className={cn(
                                                    "h-7 px-2.5 rounded-[6px] text-xs font-medium shadow-none gap-1.5",
                                                    isLoaded
                                                      ? "bg-emerald-600 hover:bg-emerald-600 text-white"
                                                      : "bg-accent hover:bg-accent-hover text-white"
                                                  )}
                                                >
                                                  {isLoaded ? (
                                                    <>
                                                      <Check className="size-3" />
                                                      <span>Loaded</span>
                                                    </>
                                                  ) : (
                                                    <>
                                                      <ArrowUpRight className="size-3" />
                                                      <span>Load Draft</span>
                                                    </>
                                                  )}
                                                </Button>

                                                <Button
                                                  type="button"
                                                  variant="outline"
                                                  size="sm"
                                                  onClick={() =>
                                                    handleCopyText(
                                                      variant.text,
                                                      vKey,
                                                      `Copied ${variant.label}`
                                                    )
                                                  }
                                                  className="h-7 px-2 rounded-[6px] bg-elevated border-lineDefault hover:bg-hover text-zinc-300 hover:text-zinc-100 text-xs shadow-none gap-1"
                                                >
                                                  {isCopied ? (
                                                    <Check className="size-3 text-emerald-400" />
                                                  ) : (
                                                    <Copy className="size-3" />
                                                  )}
                                                  <span>Copy</span>
                                                </Button>
                                              </div>

                                              {variant.tap_link && (
                                                <Button
                                                  type="button"
                                                  variant="ghost"
                                                  size="sm"
                                                  onClick={() =>
                                                    window.open(
                                                      variant.tap_link!,
                                                      "_blank",
                                                      "noopener,noreferrer"
                                                    )
                                                  }
                                                  className="h-7 px-2 rounded-[6px] text-xs text-zinc-400 hover:text-zinc-100 hover:bg-elevated gap-1"
                                                >
                                                  <ExternalLink className="size-3" />
                                                  <span>Intent</span>
                                                </Button>
                                              )}
                                            </div>
                                          </div>
                                        );
                                      })}
                                    </div>
                                  </ToolContent>
                                )}
                              </Tool>
                            );
                          }
                        }

                        return null;
                      })}
                    </MessageContent>

                    {message.role === "assistant" && !isBusy && (
                      <MessageActions>
                        {plainText && (
                          <MessageAction
                            label="Copy response"
                            onClick={() =>
                              handleCopyText(plainText, message.id, "Copied co-pilot note")
                            }
                          >
                            {copiedId === message.id ? (
                              <Check className="size-3 text-emerald-400" />
                            ) : (
                              <Copy className="size-3" />
                            )}
                            <span>Copy</span>
                          </MessageAction>
                        )}
                        {isLastAssistant && (
                          <MessageAction
                            label="Regenerate response"
                            onClick={() => regenerate({ body: { context: composerContext } })}
                          >
                            <RotateCcw className="size-3" />
                            <span>Regenerate</span>
                          </MessageAction>
                        )}
                      </MessageActions>
                    )}
                  </Message>
                );
              })
            )}

            {status === "submitted" && (
              <div className="flex items-center gap-2 text-xs text-zinc-400 px-1">
                <Loader2 className="size-3.5 animate-spin text-accent" />
                <span>Analyzing context & drafting in @surdma voice…</span>
              </div>
            )}
          </ConversationContent>
          <ConversationScrollButton />
        </Conversation>

        {/* Prompt Composer Footer */}
        <div className="p-3 border-t border-line bg-surface shrink-0">
          <PromptInput onSubmit={handlePromptSubmit}>
            <PromptInputTextarea
              value={promptInput}
              onChange={(e) => setPromptInput(e.target.value)}
              placeholder="Ask Co-Pilot to draft, sharpen, or humanize for @surdma… (Enter to send)"
              aria-label="Prompt Co-Pilot"
              disabled={isBusy}
            />
            <PromptInputToolbar>
              <PromptInputTools>
                <Badge
                  variant="outline"
                  className="h-6 px-2 rounded-[4px] bg-surface border-line font-mono text-[10.5px] font-normal text-zinc-400 capitalize"
                >
                  {compType}
                </Badge>
                {inspectedTarget?.handle && (
                  <Badge
                    variant="outline"
                    className="h-6 px-2 rounded-[4px] bg-surface border-line font-mono text-[10.5px] font-normal text-zinc-300"
                  >
                    @{inspectedTarget.handle}
                  </Badge>
                )}
                {text.trim().length > 0 && (
                  <Badge
                    variant="outline"
                    className="h-6 px-2 rounded-[4px] bg-surface border-line font-mono text-[10.5px] font-normal text-zinc-400 tabular-nums"
                  >
                    Draft: {text.length}c
                  </Badge>
                )}
              </PromptInputTools>

              <PromptInputSubmit
                status={status}
                onStop={stop}
                disabled={!promptInput.trim()}
              />
            </PromptInputToolbar>
          </PromptInput>
        </div>
      </Card>

      {/* RIGHT PANE: X Action Desk (Manual & AI-Synced Intent Builder) */}
      <Card className="bg-surface border-line rounded-[10px] p-4 sm:p-5 flex flex-col gap-4 shadow-none">
        <div className="flex items-start justify-between gap-2">
          <div>
            <h2 className="text-sm font-semibold text-zinc-100">X Action Desk</h2>
            <p className="text-xs text-zinc-500 mt-0.5">
              Prefilled X intent builder · never auto-posts.
            </p>
          </div>
          <Button
            type="button"
            variant="ghost"
            size="sm"
            onClick={clearActionDesk}
            className="h-7 px-2 rounded-[6px] text-xs text-zinc-400 hover:text-zinc-100 hover:bg-elevated"
          >
            Clear
          </Button>
        </div>

        <Separator className="bg-line" />

        {/* Action Type Segmented Control */}
        <div>
          <span className="block text-[11px] font-medium uppercase tracking-wider text-zinc-500 mb-1.5">
            Action Type
          </span>
          <div className="grid grid-cols-5 bg-input border border-line rounded-[6px] p-1 gap-0.5">
            {COMP_TYPES.map((t) => {
              const Icon = t.icon;
              const active = compType === t.id;
              return (
                <Button
                  key={t.id}
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={() => setCompType(t.id)}
                  className={cn(
                    "h-7 px-1.5 rounded-[4px] text-xs font-medium gap-1",
                    active
                      ? "bg-elevated hover:bg-elevated text-zinc-100 hover:text-zinc-100"
                      : "text-zinc-400 hover:text-zinc-200 hover:bg-transparent"
                  )}
                >
                  <Icon className="size-3 hidden sm:inline shrink-0" />
                  <span className="truncate">{t.label}</span>
                </Button>
              );
            })}
          </div>
        </div>

        {/* Target Tweet ID / Thread URL + Live Inspect */}
        {(showTweetId || showThreadUrl) && (
          <div className="space-y-2.5">
            {showTweetId && (
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="compTweetId" className="text-xs font-medium text-zinc-400">
                  Target Tweet ID
                </Label>
                <div className="flex items-center gap-1.5">
                  <Input
                    type="text"
                    id="compTweetId"
                    value={tweetId}
                    onChange={(e) => handleTweetIdChange(e.target.value)}
                    placeholder="Tweet ID or x.com/.../status/..."
                    className="h-9 px-3 rounded-[6px] bg-input border-lineDefault focus-visible:border-accent focus-visible:ring-1 focus-visible:ring-accent text-xs font-mono text-zinc-100 placeholder:text-zinc-600 shadow-none"
                  />
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={handleInspectTarget}
                    disabled={isInspecting || !tweetId.trim()}
                    aria-label="Inspect target tweet"
                    className="h-9 px-2.5 rounded-[6px] bg-elevated border-lineDefault hover:bg-hover text-zinc-200 text-xs shadow-none shrink-0 gap-1.5"
                  >
                    {isInspecting ? (
                      <Loader2 className="size-3.5 animate-spin" />
                    ) : (
                      <Search className="size-3.5" />
                    )}
                    <span>Inspect</span>
                  </Button>
                </div>
              </div>
            )}

            {showThreadUrl && (
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="compThreadUrl" className="text-xs font-medium text-zinc-400">
                  Target Thread URL
                </Label>
                <div className="flex items-center gap-1.5">
                  <Input
                    type="text"
                    id="compThreadUrl"
                    value={threadUrl}
                    onChange={(e) => handleThreadUrlChange(e.target.value)}
                    placeholder="https://x.com/handle/status/..."
                    className="h-9 px-3 rounded-[6px] bg-input border-lineDefault focus-visible:border-accent focus-visible:ring-1 focus-visible:ring-accent text-xs font-mono text-zinc-100 placeholder:text-zinc-600 shadow-none"
                  />
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={handleInspectTarget}
                    disabled={isInspecting || !threadUrl.trim()}
                    aria-label="Inspect target tweet"
                    className="h-9 px-2.5 rounded-[6px] bg-elevated border-lineDefault hover:bg-hover text-zinc-200 text-xs shadow-none shrink-0 gap-1.5"
                  >
                    {isInspecting ? (
                      <Loader2 className="size-3.5 animate-spin" />
                    ) : (
                      <Search className="size-3.5" />
                    )}
                    <span>Inspect</span>
                  </Button>
                </div>
              </div>
            )}

            {inspectError && (
              <p className="text-[11.5px] text-amber-400/90 leading-snug">{inspectError}</p>
            )}

            {inspectedTarget?.found && inspectedTarget.text && (
              <div className="rounded-[6px] bg-inset border border-line p-2.5 space-y-1">
                <div className="flex items-center justify-between gap-2 text-[11px]">
                  <span className="font-mono text-zinc-300">
                    @{inspectedTarget.handle || "unknown"}
                  </span>
                  <span className="font-mono text-zinc-500 uppercase">
                    {inspectedTarget.source}
                  </span>
                </div>
                <p className="text-xs text-zinc-400 leading-relaxed line-clamp-3">
                  {inspectedTarget.text}
                </p>
              </div>
            )}
          </div>
        )}

        {/* Draft Copy Editor + Guardrails + Quick AI Triggers */}
        {showText && (
          <div className="flex flex-col gap-2">
            <div className="flex items-center justify-between">
              <Label htmlFor="compText" className="text-xs font-medium text-zinc-400">
                Draft Copy (@surdma voice)
              </Label>
              <span
                className={cn(
                  "font-mono text-[11px] tabular-nums",
                  text.length > 280
                    ? "text-red-400 font-semibold"
                    : text.length >= 240
                      ? "text-amber-400"
                      : "text-zinc-500"
                )}
              >
                {text.length} / 280
              </span>
            </div>

            <div className="rounded-[6px] bg-input border border-lineDefault focus-within:border-accent/70 transition-colors">
              <Textarea
                id="compText"
                rows={4}
                value={text}
                onChange={(e) => setText(e.target.value)}
                placeholder="Write a sharp, direct reply or take — or load an option from Co-Pilot…"
                className="w-full bg-transparent px-3 py-2.5 text-sm text-zinc-100 placeholder:text-zinc-600 border-0 focus-visible:ring-0 shadow-none resize-y leading-relaxed"
              />
              <div className="flex flex-wrap items-center gap-2 px-3 py-1.5 border-t border-line/70 bg-inset/60">
                <DraftChecksRow checks={checks} />
                {aiTells.length > 0 && (
                  <>
                    <span className="text-zinc-700">·</span>
                    <span className="text-[11px] text-amber-400">
                      AI tell: {aiTells[0]}
                    </span>
                  </>
                )}
              </div>
            </div>

            {/* Quick AI Refinement Buttons */}
            <div className="flex flex-wrap items-center gap-1.5 pt-0.5">
              {QUICK_REFINEMENTS.map((item) => (
                <Button
                  key={item.label}
                  type="button"
                  variant="outline"
                  size="sm"
                  disabled={isBusy}
                  onClick={() => dispatchPrompt(item.prompt)}
                  className="h-6 px-2 rounded-[4px] bg-inset border-line hover:border-lineDefault hover:bg-elevated text-[11px] font-normal text-zinc-400 hover:text-zinc-100 shadow-none gap-1"
                >
                  <RefreshCw className="size-2.5" />
                  <span>{item.label}</span>
                </Button>
              ))}
            </div>
          </div>
        )}

        {/* Live X Preview */}
        {showText && text.trim().length > 0 && (
          <div className="rounded-[6px] bg-inset border border-line p-3 space-y-1.5">
            <div className="flex items-center justify-between text-[11px]">
              <span className="font-semibold text-zinc-200">
                surdma <span className="font-mono font-normal text-zinc-500">@surdma</span>
              </span>
              <span className="font-mono text-zinc-500 uppercase">{compType} preview</span>
            </div>
            <p className="text-[13px] text-zinc-200 leading-relaxed whitespace-pre-wrap break-words">
              {text}
            </p>
          </div>
        )}

        <Separator className="bg-line" />

        {/* Primary Execution Actions */}
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Button
              type="button"
              size="sm"
              disabled={isBuilding}
              onClick={() => trigger(false)}
              className="h-8 px-4 rounded-[6px] bg-accent hover:bg-accent-hover text-white text-xs font-semibold shadow-none gap-1.5"
            >
              <ExternalLink className="size-3.5" />
              <span>Open on X</span>
            </Button>
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={isBuilding}
              onClick={() => trigger(true)}
              className="h-8 px-3 rounded-[6px] bg-elevated hover:bg-hover border-lineDefault text-zinc-100 hover:text-zinc-100 text-xs font-medium shadow-none gap-1.5"
            >
              <Chrome className="size-3.5" />
              <span>Open in Chrome</span>
            </Button>
          </div>

          {showText && (
            <Button
              type="button"
              variant="ghost"
              size="sm"
              disabled={!text.trim()}
              onClick={() => handleCopyText(text, "desk-copy", "Copied draft copy")}
              className="h-8 px-2.5 rounded-[6px] text-xs text-zinc-400 hover:text-zinc-100 hover:bg-elevated gap-1"
            >
              {copiedId === "desk-copy" ? (
                <Check className="size-3.5 text-emerald-400" />
              ) : (
                <Copy className="size-3.5" />
              )}
              <span>Copy</span>
            </Button>
          )}
        </div>
      </Card>
    </div>
  );
}
