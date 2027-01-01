import type { CreateClientConfig } from "./generated/client.gen";

/** Passed to the generated API client when it starts. */
export const createClientConfig: CreateClientConfig = (config) => ({
  ...config,
  baseUrl: process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000",
  // Sends the session cookie. JavaScript can't read it, because it is HttpOnly.
  credentials: "include",
});
