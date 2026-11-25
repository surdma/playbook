import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import type { EnrichedItem } from "../../api/types";
import { QueueView } from "./QueueView";

const SAMPLE_ITEMS: EnrichedItem[] = [
  {
    id: 1,
    batch_id: 1,
    n: 1,
    kind: "reply",
    section: "Backend / AI",
    send_at: "11:40",
    tweet_id: "2124806688947781738",
    thread_url: "https://x.com/levelsio/status/2124806688947781738",
    author_handle: "levelsio",
    author_followers: 500000,
    posted_at_lagos: "11:06 WAT",
    posted_at_utc: "2026-11-23T10:06:06Z",
    age_when_found_min: 15,
    age_note: null,
    flag_over_45: false,
    context: "Edge blocking observation",
    text: "blocking tor exit nodes at the edge takes two minutes",
    item_status: "unsent",
    tap_link: "https://x.com/intent/post?in_reply_to=1&text=test",
    verified_on_x: false,
    verified_url: null,
    author_intel: {
      display_name: "Pieter Levels",
      handle: "levelsio",
      cohort: "AI / Dev Leader",
      feed_source: "for_you",
      prior_engaged: false,
      followers: 500000,
    },
    source_tweet: {
      text: "Someone is flooding my blocklist via Tor",
      posted_at_lagos: "11:06 WAT",
      posted_at_utc: "2026-11-23T10:06:06Z",
      url: "https://x.com/levelsio/status/2124806688947781738",
    },
    thread_intel: {
      views: "7K",
      views_num: 7000,
      likes: "45",
      likes_num: 45,
      replies: "10",
      replies_num: 10,
      retweets: "5",
      retweets_num: 5,
      age_min: 15,
      age_when_found_min: 15,
      synced_at_utc: null,
      views_per_min: "467",
      views_per_min_num: 467,
      engagement_rate: "0.9%",
      saturation_label: "Wide Open",
      freshness_label: "Prime",
      quality_score: 88,
      grade: "Prime Window",
      grade_tone: "prime",
      freshness_score: 86,
      openness_score: 84,
      traction_score: 78,
      verdict: "Fresh (15m)",
    },
    draft_variants: [
      {
        label: "Option 1",
        angle: "Primary",
        text: "blocking tor exit nodes at the edge takes two minutes",
        tap_link: "https://x.com/intent/post?in_reply_to=1&text=v1",
      },
      {
        label: "Option 2",
        angle: "Punchy",
        text: "nothing validates a blocklist faster than a tor flood",
        tap_link: "https://x.com/intent/post?in_reply_to=1&text=v2",
      },
    ],
    growth: {
      score: 84,
      grade: "Prime Signal",
      tone: "prime",
      base: 84,
      risk: 0,
      risk_flags: [],
      bot_safety: "Human spacing OK",
      components: { reach: 30, opportunity: 22, freshness: 15, momentum: 13, fit: 4 },
      why: "Reach 30 + Open 22 + Fresh 15 + Momentum 13 + Fit 4 - Risk 0",
    },
  },
  {
    id: 2,
    batch_id: 1,
    n: 2,
    kind: "original",
    section: "Backend",
    send_at: "12:20",
    tweet_id: null,
    thread_url: null,
    author_handle: "surdma",
    author_followers: null,
    posted_at_lagos: null,
    posted_at_utc: null,
    age_when_found_min: null,
    age_note: null,
    flag_over_45: false,
    context: "Original banter",
    text: "idempotency keys save weekends",
    item_status: "unsent",
    tap_link: "https://x.com/intent/post?text=idempotency%20keys%20save%20weekends",
    verified_on_x: false,
    verified_url: null,
    author_intel: {
      display_name: "surdma",
      handle: "surdma",
      cohort: "Your Account",
      feed_source: "original",
      prior_engaged: true,
      followers: null,
    },
    source_tweet: null,
    thread_intel: null,
    draft_variants: [
      {
        label: "Option 1",
        angle: "Primary",
        text: "idempotency keys save weekends",
        tap_link: "https://x.com/intent/post?text=idempotency%20keys%20save%20weekends",
      },
    ],
    growth: null,
  },
];

describe("QueueView (exact 1:1 translation)", () => {
  it("renders skeleton when loading", () => {
    render(
      <QueueView
        items={[]}
        isLoading={true}
        hasBatch={true}
        onCopy={vi.fn()}
      />
    );
    expect(screen.getByLabelText("Loading queue items")).toBeInTheDocument();
  });

  it("renders empty state when no batches exist and fires onPullQueue", async () => {
    const user = userEvent.setup();
    const onPullQueue = vi.fn();
    render(
      <QueueView
        items={[]}
        isLoading={false}
        hasBatch={false}
        onCopy={vi.fn()}
        onPullQueue={onPullQueue}
      />
    );
    expect(screen.getByText(/no auravibe batches yet/i)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /pull fresh queue/i }));
    expect(onPullQueue).toHaveBeenCalledTimes(1);
  });

  it("splits replies into main stream and originals into right aside, switches V1/V2, and fires callbacks", async () => {
    const user = userEvent.setup();
    const onUpdateStatus = vi.fn();
    const onOpenInChrome = vi.fn();
    render(
      <QueueView
        items={SAMPLE_ITEMS}
        isLoading={false}
        hasBatch={true}
        onCopy={vi.fn()}
        onUpdateStatus={onUpdateStatus}
        onOpenInChrome={onOpenInChrome}
      />
    );

    // Main queue has Pieter Levels reply + Growth pill + Original Posts aside has original item
    expect(screen.getByText("Prime Signal")).toBeInTheDocument();
    expect(screen.getByText("Original Posts")).toBeInTheDocument();
    expect(screen.getByText("idempotency keys save weekends")).toBeInTheDocument();

    // Switch variant tab V2 Punchy
    await user.click(screen.getByRole("tab", { name: /V2\s*Punchy/i }));
    expect(
      screen.getByText("nothing validates a blocklist faster than a tor flood")
    ).toBeInTheDocument();

    // Cycle sort button
    await user.click(screen.getByRole("button", { name: /sort: growth priority/i }));
    expect(screen.getByRole("button", { name: /sort: schedule/i })).toBeInTheDocument();

    // Mark Sent + Open in Chrome
    await user.click(screen.getByRole("button", { name: "Mark Sent" }));
    expect(onUpdateStatus).toHaveBeenCalledWith(
      1,
      "sent",
      "nothing validates a blocklist faster than a tor flood"
    );

    await user.click(screen.getByRole("button", { name: "Open in Chrome" }));
    expect(onOpenInChrome).toHaveBeenCalledWith(
      "https://x.com/intent/post?in_reply_to=1&text=v2",
      1
    );
  });
});
