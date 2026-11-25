import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ComposerView } from "./ComposerView";

function makeUiMessageSseResponse(chunks: unknown[]): Response {
  const encoder = new TextEncoder();
  const body = new ReadableStream<Uint8Array>({
    start(controller) {
      for (const chunk of chunks) {
        controller.enqueue(encoder.encode(`data: ${JSON.stringify(chunk)}\n\n`));
      }
      controller.enqueue(encoder.encode("data: [DONE]\n\n"));
      controller.close();
    },
  });

  return new Response(body, {
    status: 200,
    headers: {
      "content-type": "text/event-stream",
      "x-vercel-ai-ui-message-stream": "v1",
    },
  });
}

describe("ComposerView (AI Elements + AI SDK end-to-end)", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("streams AI drafts via useChat, loads a variant into the Action Desk, and builds X intent", async () => {
    const user = userEvent.setup({ delay: null });
    const onBuildIntent = vi.fn();

    const fetchSpy = vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = typeof input === "string" ? input : input instanceof Request ? input.url : String(input);
      if (url.includes("/composer/status")) {
        return new Response(
          JSON.stringify({ provider: "local", model: "auravibe-voice-v1", live: false }),
          { status: 200, headers: { "content-type": "application/json" } }
        );
      }
      if (url.includes("/composer/chat")) {
        return makeUiMessageSseResponse([
          { type: "start", messageId: "msg_test_1" },
          { type: "start-step" },
          { type: "reasoning-start", id: "r1" },
          { type: "reasoning-delta", id: "r1", delta: "Picked a concrete Lagos backend angle." },
          { type: "reasoning-end", id: "r1" },
          { type: "text-start", id: "t1" },
          { type: "text-delta", id: "t1", delta: "Here is a sharp reply ready to load." },
          { type: "text-end", id: "t1" },
          {
            type: "tool-input-available",
            toolCallId: "tc_drafts",
            toolName: "proposeDrafts",
            input: { actionType: "reply", count: 1 },
          },
          {
            type: "tool-output-available",
            toolCallId: "tc_drafts",
            output: {
              actionType: "reply",
              engine: "local:auravibe-voice-v1",
              variants: [
                {
                  label: "Option 1",
                  angle: "Concrete Dev",
                  text: "most webhook bugs disappear once you make the handler idempotent from day one.",
                  audit: {
                    length: 78,
                    words: 13,
                    under280: true,
                    noHashtag: true,
                    noEmDash: true,
                    noAiTells: true,
                    issues: [],
                    passed: true,
                  },
                  tap_link:
                    "https://x.com/intent/post?in_reply_to=2124806688947781738&text=most%20webhook%20bugs",
                },
              ],
            },
          },
          { type: "finish-step" },
          { type: "finish", finishReason: "stop" },
        ]);
      }
      return new Response("Not Found", { status: 404 });
    });

    render(<ComposerView onBuildIntent={onBuildIntent} />);

    // Paste full X URL into Target Tweet ID -> auto-extracts numeric ID
    await user.type(
      screen.getByLabelText("Target Tweet ID"),
      "https://x.com/levelsio/status/2124806688947781738"
    );
    expect(screen.getByLabelText("Target Tweet ID")).toHaveValue("2124806688947781738");

    // Send prompt via AI Elements PromptInput
    await user.type(
      screen.getByLabelText("Prompt Co-Pilot"),
      "Draft a concrete backend reply"
    );
    await user.click(screen.getByRole("button", { name: "Send prompt" }));

    // Wait for streamed coaching text & tool variant card
    await waitFor(() => {
      expect(screen.getByText("Here is a sharp reply ready to load.")).toBeInTheDocument();
      expect(
        screen.getByText(
          "most webhook bugs disappear once you make the handler idempotent from day one."
        )
      ).toBeInTheDocument();
    });

    // Load Draft into Action Desk
    await user.click(screen.getByRole("button", { name: /load draft/i }));
    expect(screen.getByLabelText(/draft copy/i)).toHaveValue(
      "most webhook bugs disappear once you make the handler idempotent from day one."
    );

    // Open on X triggers onBuildIntent with the loaded draft & extracted tweet_id
    await user.click(screen.getByRole("button", { name: "Open on X" }));
    expect(onBuildIntent).toHaveBeenCalledWith(
      {
        type: "reply",
        text: "most webhook bugs disappear once you make the handler idempotent from day one.",
        tweet_id: "2124806688947781738",
        thread_url: null,
      },
      false
    );

    expect(fetchSpy).toHaveBeenCalled();
  }, 15_000);
});
