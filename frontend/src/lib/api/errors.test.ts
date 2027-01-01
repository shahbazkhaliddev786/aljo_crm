import { expect, test } from "vitest";

import { getErrorMessage, isUnauthorized, toApiError } from "./errors";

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

test("keeps the status and message of an API error", () => {
  const error = toApiError({ detail: "Not signed in" }, new Response(null, { status: 401 }));
  expect(isUnauthorized(error)).toBe(true);
  expect(getErrorMessage(error)).toBe("Not signed in");
});

test("does not treat a network failure as being signed out", () => {
  const failure = new TypeError("Failed to fetch");
  expect(toApiError(failure, undefined)).toBe(failure);
  expect(isUnauthorized(failure)).toBe(false);
});
