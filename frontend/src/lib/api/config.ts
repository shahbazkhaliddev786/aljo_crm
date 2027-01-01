import type { CreateClientConfig } from "./generated/client.gen";

/** Passed to the generated API client when it starts. */
export const createClientConfig: CreateClientConfig = (config) => ({
  ...config,
  baseUrl: process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000",
});
