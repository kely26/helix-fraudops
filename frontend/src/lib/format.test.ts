import { describe, expect, it } from "vitest";

import { titleCase } from "./format";

describe("titleCase", () => {
  it("formats snake case values", () => {
    expect(titleCase("in_review")).toBe("In Review");
  });
});
