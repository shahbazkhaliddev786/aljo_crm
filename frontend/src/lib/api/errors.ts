/** An error response from the API, including its HTTP status. */
export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly detail: unknown,
  ) {
    super(`The API responded with status ${status}`);
    this.name = "ApiError";
  }
}

/** Adds the HTTP status to errors thrown by the generated client. */
export function toApiError(error: unknown, response: Response | undefined): unknown {
  if (!response) return error;
  const hasDetail = typeof error === "object" && error !== null && "detail" in error;
  return new ApiError(response.status, hasDetail ? error.detail : undefined);
}

export function isUnauthorized(error: unknown): boolean {
  return error instanceof ApiError && error.status === 401;
}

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
