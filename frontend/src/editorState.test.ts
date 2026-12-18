import { describe, it, expect } from "vitest";
import { handoffAvailable, failureState } from "./editorState";
describe("editor controls", () => {
  it("enables handoff only for the acknowledged approved version", () => {
    expect(handoffAvailable(3, 3, "Saved")).toBe(true);
    for (const state of [
      "Saving…",
      "Unsaved",
      "Save failed",
      "Version conflict",
    ])
      expect(handoffAvailable(3, 3, state)).toBe(false);
    expect(handoffAvailable(null, 3, "Saved")).toBe(false);
    expect(handoffAvailable(2, 3, "Saved")).toBe(false);
  });
  it("distinguishes conflicting writes from recoverable connection failures", () => {
    expect(failureState(Error("A newer version exists."))).toBe(
      "Version conflict",
    );
    expect(failureState(Error("Failed to fetch"))).toBe("Save failed");
  });
});
