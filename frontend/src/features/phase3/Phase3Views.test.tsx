import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { LikesView } from "../likes/LikesView";
import { ReportView } from "../report/ReportView";
import { SparesView } from "../spares/SparesView";

describe("Phase 3 views (Spares, Likes, Report)", () => {
  it("renders SparesView empty state", () => {
    render(<SparesView items={[]} isLoading={false} onCopy={vi.fn()} />);
    expect(screen.getByText(/no spare targets in this batch/i)).toBeInTheDocument();
  });

  it("renders LikesView items and toggles Mark Done", async () => {
    const user = userEvent.setup();
    const onUpdateLike = vi.fn();
    render(
      <LikesView
        likes={[
          {
            id: 7,
            batch_id: 1,
            tweet_id: "2124806688947781738",
            handle: "levelsio",
            why: "Fresh thread",
            tap_link: "https://x.com/intent/like?tweet_id=2124806688947781738",
            status: "unsent",
          },
        ]}
        isLoading={false}
        onUpdateLike={onUpdateLike}
      />
    );
    expect(screen.getByText("@levelsio")).toBeInTheDocument();
    expect(screen.getByText("0/1 done")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /mark done/i }));
    expect(onUpdateLike).toHaveBeenCalledWith(7, "done");
  });

  it("renders ReportView markdown and copies on click", async () => {
    const user = userEvent.setup();
    const onCopy = vi.fn();
    render(
      <ReportView
        reportMd={"# AuraVibe Report\n\nAll signals live."}
        generated={false}
        isLoading={false}
        onCopy={onCopy}
      />
    );
    expect(screen.getByText(/imported report/i)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /copy markdown/i }));
    expect(onCopy).toHaveBeenCalledWith("# AuraVibe Report\n\nAll signals live.");
  });
});
