const FALLBACK = "Something went wrong. Please try again.";

/**
 * Turns an API error into text for the user. FastAPI sends `detail` as a string
 * for business errors and as a list of field errors for invalid input.
 */
export function getErrorMessage(error: unknown): string {
  if (typeof error !== "object" || error === null || !("detail" in error)) {
    return FALLBACK;
  }
  const { detail } = error;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    const messages = detail.flatMap((item) =>
      typeof item?.msg === "string"
        ? [`${String(item.loc?.at(-1) ?? "Input").replaceAll("_", " ")}: ${item.msg}`]
        : [],
    );
    if (messages.length > 0) return messages.join(". ");
  }
  return FALLBACK;
}
