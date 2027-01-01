import { expect, test } from "vitest";

import { getErrorMessage } from "./errors";

test("shows the message from a business error", () => {
  expect(getErrorMessage({ detail: "Contact not found" })).toBe("Contact not found");
});

test("names the field in a validation error", () => {
  const error = { detail: [{ loc: ["body", "first_name"], msg: "Field required" }] };
  expect(getErrorMessage(error)).toBe("first name: Field required");
});

test.each([undefined, null, new TypeError("Failed to fetch"), { detail: [] }])(
  "falls back to a generic message for %s",
  (error) => {
    expect(getErrorMessage(error)).toBe("Something went wrong. Please try again.");
  },
);
