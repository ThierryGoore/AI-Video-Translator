import { describe, expect, it } from "vitest";
import { bytes, timecode } from "../lib/format";
import { errorMessage } from "../lib/api";

describe("format", () => {
  it("formats timecodes", () => {
    expect(timecode(0)).toBe("00:00");
    expect(timecode(65_000)).toBe("01:05");
    expect(timecode(3_725_000)).toBe("1:02:05");
  });
  it("formats bytes", () => {
    expect(bytes(512)).toBe("512 o");
    expect(bytes(1536)).toBe("1.5 Ko");
    expect(bytes(5 * 1024 ** 3)).toBe("5.0 Go");
  });
});

describe("errorMessage", () => {
  it("reads DRF detail and field errors", () => {
    expect(errorMessage({ detail: "Nope" })).toBe("Nope");
    expect(errorMessage({ email: ["Invalid.", "Taken."] })).toBe("email: Invalid. Taken.");
    expect(errorMessage({ non_field_errors: ["Languages must differ."] })).toBe("Languages must differ.");
  });
});
